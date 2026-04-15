#!/usr/bin/env python3.11

import os

from flask import Flask, render_template, g as flask_globals

app = Flask(__name__, static_folder='static')

@app.route("/player")
def flask_render_player():
    return render_template('player.html')

@app.route("/", methods=['GET'])
def flask_render_trivia_login():
    return render_template('trivia/login.html')

@app.route("/login", methods=['POST'])
def flask_render_trivia_login_cmd():
    return '<meta http-equiv="refresh" content="0; url=/play">'

@app.route("/play")
def flask_render_trivia_map():
    return render_template('trivia/map.html', route='map')

@app.route("/rankings")
def flask_render_trivia_rank():
    return render_template('trivia/rankings.html', route='rank')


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

    app.run(debug=True)