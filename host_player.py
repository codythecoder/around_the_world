#!/usr/bin/env python3.11

from collections import defaultdict
import json
import os
import queue
import random
import re
import csv
import time
from typing import Any, Literal, NotRequired, Optional, TypedDict

import flask
from flask import render_template

from src.trivia_types import User_Details, Ordered_Users

app = flask.Flask(__name__, static_folder='static')
app.secret_key = 'EMPTY'

all_users: dict[str, User_Details] = {}

USER_INACTIVE_TIME = 60*30  # 30 minutes
HOST_PASSWORD = 'password123'
HOST_NAME = 'john smith'


with open('src/banned_names.csv', encoding='utf8') as f:
    BANNED_NAMES = [
        (re.compile(line[0]), line[1])
        for line in csv.reader(f)
        if line
    ]

StreamSongState = TypedDict('StreamSongState', {
    'start': int,
    'end': int,
    'guess_end': int,
    'type': Literal['song'],
})
StreamNotification = TypedDict('StreamNotification', {
    'msg': str,
    'username': str,
    'type': Literal['notification'],
})
StreamPoints = TypedDict('StreamPoints', {
    'username': str,
    'points': int,
    'type': Literal['points'],
})
StreamData = StreamSongState | StreamNotification | StreamPoints


class IdNamedQueue(queue.Queue):
    id_count = 0
    def __init__(
            self,
            maxsize: Optional[int] = None,
            ) -> None:

        if maxsize is not None:
            super().__init__(maxsize)
        else:
            super().__init__()

        self.id = self.id_count
        self.id_count += 1

    def __eq__(self, value: 'IdNamedQueue') -> bool:
        return self.id == value.id



class NotificationAnnouncer:
    def __init__(self):
        self.listeners: dict[str, list[queue.Queue]] = defaultdict(list)
        self.curr_id = 0

    def listen(self, stream: str):
        q = IdNamedQueue(maxsize=5)
        self.listeners[stream].append(q)
        return q

    def announce(self, stream: str, data: StreamData):
        for listener in self.listeners[stream]:
            try:
                listener.put_nowait(data)
            except queue.Full:
                del listener

    def unlisten(self, stream: str, listener: IdNamedQueue) -> None:
        self.listeners[stream].remove(listener)



def update_user(username: str) -> None:
    if username in all_users:
        all_users[username]['last_login'] = time.time()

def get_user_inactive_seconds(username: str) -> float | None:
    if username in all_users:
        return time.time() - all_users[username]['last_login']

def get_if_user_active(username: str | None) -> bool:
    if username is None:
        return False

    if username not in all_users:
        return False

    inactive = get_user_inactive_seconds(username)
    if inactive is None:
        return False

    return inactive < USER_INACTIVE_TIME

def get_from_session(key: str) -> None | Any:
    if key not in flask.session:
        return None
    return flask.session[key]

def catch_banned_names(username: str | None) -> str | None:
    if not username:
        return None

    lowername = username.lower()

    for search, message in BANNED_NAMES:
        if search.fullmatch(lowername.lower()):
            return message

    return None

def get_ordered_users() -> Ordered_Users:
    return list(
        sorted(
            all_users.values(),
            key=lambda x: x['points'],
            reverse=True
        )
    )

def add_points(username: str, points: int) -> None:
    if username not in all_users:
        return
    all_users[username]['points'] += points
    notification_manager.announce(username, data={
        'type': 'points',
        'username': username,
        'points': points,
    })



@app.route("/player")
def flask_render_player():
    return render_template('player.html')


@app.route("/", methods=['GET'])
def flask_render_trivia_login():
    username = get_from_session('name')
    error = flask.request.args.get('error')
    if get_if_user_active(username):
        return '<meta http-equiv="refresh" content="0; url=/play">'

    return render_template('trivia/login.html', players=all_users, error=error)


@app.route("/login", methods=['POST'])
def flask_render_trivia_login_cmd():
    username = flask.request.form.get('username')
    username = username.strip() if username else username

    banned_name_message = catch_banned_names(username)
    if banned_name_message is not None:
        if 'banned_attempts' not in flask.session:
            flask.session['banned_attempts'] = []
        flask.session['banned_attempts'].append(username)

        url = flask.url_for('flask_render_trivia_login', error=banned_name_message)
        return f'<meta http-equiv="refresh" content="0; url={url}">'


    if 'banned_attempts' in flask.session:
        print('attemping log in:', username)
        print('failed attempts:', flask.session['banned_attempts'])


    assert username


    if username == HOST_PASSWORD:
        username = HOST_NAME


    if get_if_user_active(username):
        print('user already logged in')
        # don't let someone log in to an existing user
        return '<meta http-equiv="refresh" content="0; url=/?fail=user already logged in">'

    elif username in all_users:
        all_users[username]['last_login'] = time.time()
        return '<meta http-equiv="refresh" content="0; url=/play">'

    else:
        flask.session['name'] = username
        all_users[username] = {
            'points': 0,
            'username': username,
            'real_name': '',
            'last_login': time.time()
        }
        return '<meta http-equiv="refresh" content="0; url=/play">'


@app.route("/play")
def flask_render_trivia_map():
    username = get_from_session('name')

    if not get_if_user_active(username):
        return '<meta http-equiv="refresh" content="0; url=/">'

    if username is None:
        return 'Error in page'

    return render_template('trivia/map.html', players=all_users, route='map')


@app.route("/rankings")
def flask_render_trivia_rank():
    username = get_from_session('name')

    if not get_if_user_active(username):
        return '<meta http-equiv="refresh" content="0; url=/">'

    if username is None:
        return 'Error in page'

    update_user(username)

    user_list = get_ordered_users()

    print(f'{user_list=}')

    return render_template('trivia/rankings.html', players=all_users, route='rank', ranked_players=user_list)


@app.route("/data/<file>")
def get_player_details(file):
    if file == 'players.json':
        return all_users
    elif file == 'ranks.json':
        return get_ordered_users()
    elif file == 'current_song.json':
        return {
            'start': time.time(),
            'end': time.time()+60*3,
            'guess_end': time.time() + 60,
            'type': 'song',
        }

    flask.abort(404)


@app.route('/listen/<stream>', methods=['GET'])
def listen(stream):
    print('opening stream:', stream)

    def stream_data():
        messages = notification_manager.listen(stream)
        try:
            while True:
                msg = messages.get()  # blocks until a new message arrives
                print(f'sending message {stream}: {msg=}')
                yield f'data: {json.dumps(msg)}\n\n'

        finally:
            print('closing stream:', stream)
            # TODO get this to offload correctly
            # points_announcer.unlisten(stream, messages)

    return flask.Response(stream_data(), mimetype='text/event-stream')


@app.route('/submit/<key>', methods=['POST'])
def submit(key):
    global guess_queue
    print('submitting', key)
    try:
        data = flask.request.get_json()
    except Exception as e:
        print(e)
        data = {}
    print(data)
    if key == 'guess':
        username = data.get('username')
        allowed = True
        for guess in guess_queue:
            if guess['username'] == username:
                allowed = False
        assert username
        if allowed:
            notification_manager.announce(username, data={
                'type': 'notification',
                'username': username,
                'msg': f'guessed {data["country"]}',
            })
            guess_queue.append(data)
        else:
            guess_queue = [g for g in guess_queue if g['username'] != username]
            notification_manager.announce(username, data={
                'type': 'notification',
                'username': username,
                'msg': f'updated guess: {data["country"]}',
            })
            guess_queue.append(data)

        return {}, 200

    elif key == 'send_message':
        username = data.get('username')
        message = data.get('message')
        if username and message:
            notification_manager.announce(username, data={
                'type': 'notification',
                'username': username,
                'msg': message,
            })
            return {}, 200
        return {}, 500


    elif key == 'commit':
        print('commit')
        for guess in guess_queue:
            print(guess)
            points = random.randrange(1000)
            add_points(guess['username'], points)
            notification_manager.announce(guess['username'], data={
                'type': 'notification',
                'username': guess['username'],
                'msg': f'+{points} POINTS',
            })

        guess_queue = []
        return {}, 200

    elif key == 'real_name':
        all_users[data['username']]['real_name'] = data['real_name']
        return {}, 200


    flask.abort(404)


@app.route('/messages')
def messages():
    return render_template('messages.html', players=all_users)


@app.route('/favicon.ico')
def favicon():
    return flask.send_from_directory(
        os.path.join(app.root_path, 'static'),
        'img/icon.ico',
        mimetype='image/vnd.microsoft.icon'
    )


notification_manager = NotificationAnnouncer()
guess_queue = []

if __name__ == "__main__":
    if not os.path.exists('./static/data'):
        os.mkdir('./static/data')

    if not os.path.exists('./static/data/lyrics'):
        os.mkdir('./static/data/lyrics')

    if not os.path.exists('./static/data/audio'):
        os.mkdir('./static/data/audio')

    if not os.path.exists('./static/data/album_art'):
        os.mkdir('./static/data/album_art')

    if not os.path.exists('./static/data/countries.json'):
        with open('./static/data/countries.json', 'w', encoding='utf8') as f:
            f.write('[{"Country":"Australia","lat":-27.0,"long":133.0}]')

    app.run(debug=True, host='0.0.0.0', port=80)
