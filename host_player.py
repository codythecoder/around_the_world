#!/usr/bin/env python3.11

import os
import re
import csv
import time
from typing import Any, Optional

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

def catch_banned_names(username: str) -> str | None:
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



@app.route("/player")
def flask_render_player():
    return render_template('player.html')


@app.route("/", methods=['GET'])
def flask_render_trivia_login():
    username = get_from_session('name')
    if get_if_user_active(username):
        return '<meta http-equiv="refresh" content="0; url=/play">'

    return render_template('trivia/login.html', players=all_users)


@app.route("/login", methods=['POST'])
def flask_render_trivia_login_cmd():
    username = flask.request.form['username']

    banned_name_message = catch_banned_names(username)
    if banned_name_message is not None:
        if 'banned_attempts' not in flask.session:
            flask.session['banned_attempts'] = []
        flask.session['banned_attempts'].append(username)

        return f'<h2>{banned_name_message}</h2><h3><a href="/">back</a></h3>'

    if 'banned_attempts' in flask.session:
        print('attemping log in:', username)
        print('failed attempts:', flask.session['banned_attempts'])


    if username == HOST_PASSWORD:
        username = HOST_NAME


    if get_if_user_active(username):
        print('user already logged in')
        # don't let someone log in to an existing user
        return '<meta http-equiv="refresh" content="0; url=/">'

    flask.session['name'] = username
    all_users[username] = {
        'points': 0,
        'name': username,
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

    flask.abort(404)


@app.route('/favicon.ico')
def favicon():
    return flask.send_from_directory(
        os.path.join(app.root_path, 'static'),
        'img/icon.ico',
        mimetype='image/vnd.microsoft.icon'
    )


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
