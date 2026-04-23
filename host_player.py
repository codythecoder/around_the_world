#!/usr/bin/env python3.11

import os
import re
import csv
import time
from typing import Any

from flask import Flask, render_template, session, request

app = Flask(__name__, static_folder='static')
app.secret_key = 'EMPTY'

active_users: dict[str, float] = {}
all_users: dict[str, dict[str, Any]] = {}

USER_INACTIVE_TIME = 60*30  # 30 minutes


with open('src/banned_names.csv', encoding='utf8') as f:
    BANNED_NAMES = [
        (re.compile(line[0]), line[1])
        for line in csv.reader(f)
        if line
    ]


def update_user(username: str) -> None:
    active_users[username] = time.time()

def get_user_inactive_seconds(username: str) -> float:
    return time.time() - active_users[username]

def get_from_session(key: str) -> None | Any:
    if key not in session:
        return None
    return session[key]

def catch_banned_names(username: str) -> str | None:
    lowername = username.lower()

    for search, message in BANNED_NAMES:
        if search.fullmatch(lowername.lower()):
            return message

    return None



@app.route("/player")
def flask_render_player():
    return render_template('player.html')


@app.route("/", methods=['GET'])
def flask_render_trivia_login():
    if 'name' in session and session['name'] in active_users:
        return '<meta http-equiv="refresh" content="0; url=/play">'
    return render_template('trivia/login.html')


@app.route("/login", methods=['POST'])
def flask_render_trivia_login_cmd():
    username = request.form['username']

    banned_name_message = catch_banned_names(username)
    if banned_name_message is not None:
        if 'banned_attempts' not in session:
            session['banned_attempts'] = []
        session['banned_attempts'].append(username)

        return f'<h2>{banned_name_message}</h2><h3><a href="/">back</a></h3>'


    if username in active_users and get_user_inactive_seconds(username) < USER_INACTIVE_TIME:
        # don't let someone log in to an existing user
        return '<meta http-equiv="refresh" content="0; url=/">'

    session['name'] = username
    all_users[username] = {
        'points': 0
    }
    return '<meta http-equiv="refresh" content="0; url=/play">'


@app.route("/play")
def flask_render_trivia_map():
    username = get_from_session('name')
    if not username:
        return '<meta http-equiv="refresh" content="0; url=/">'

    update_user(username)

    return render_template('trivia/map.html', route='map')


@app.route("/rankings")
def flask_render_trivia_rank():
    username = get_from_session('name')
    if not username:
        return '<meta http-equiv="refresh" content="0; url=/">'

    update_user(username)

    user_list = list(
        enumerate(
            sorted(
                all_users.items(),
                key=lambda x: x[1]['points'],
                reverse=True
            )
        )
    )

    return render_template('trivia/rankings.html', route='rank', all_users=user_list)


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
