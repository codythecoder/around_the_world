#!/usr/bin/env python3.11

import ast
from collections import defaultdict
from dataclasses import asdict, dataclass
import json
import operator
import csv
import os
import sys
import time
from typing import Any, Literal, Optional, TypedDict

import pygame


Quantize_Type = TypedDict('Quantize_Type', {'start':float,'BPM':int,'quantization':int})
Lyric_Settings = TypedDict('Lyric_Settings', {
    'BPM': Optional[list[Quantize_Type]],
    'read_direction': Optional[Literal['lt','lb','rt','rb','tl','tr','bl','br']],
    'country': str,
    'filename': Optional[str],
    'title': Optional[str],
    'artist': Optional[str],
    'song_length': Optional[float],
})


lyric_folder = r'static/data/lyrics'
audio_folder = r'static/data/audio'

lyric_settings: Lyric_Settings = defaultdict(lambda: None, {
    'country': 'ghana',
    'BPM': [
        {'start':0.2, 'BPM':128, 'quantization':2},
    ],
    'read_direction': 'lt',
    'filename': r'Ata Kak - Batakari - 05 Yasi Town.mp3',
    'title': 'Yasi Town',
    'artist': 'Ata Kak',
    # 'song_length': None,
})  # type: ignore

ACTION: Literal['play', 'recalc', 'test bpm'] = 'play'

LYRIC_TEXT = """
Yetri ho dwono, wedee a atwintwan yi
Ennye yaree, na aka yen ahye dan mu
ennfa ho ne, nea okura poma
yefre no nyinkyerɛ, Onyame nhyira

Metaa mete se, mmrantee na wogye wani
nanso wose sen, nkokoraa yenya bia a ennye
metaa mete se, mmaayewa na wogye wani
nanso wose sen, mmerewa yenya bia ennye

Akokora, mese twiakae, mente gyae
Maberewa, nso akase onfui ta
Akokora, mese twiakae, mente gyae
Maberewa, nso akase onfui ta

Nkokora ne mmerewa moma yengye yani
odwan bewu nase onnwu a yennfre no odwan funu
Nkokora ne mmerewa moma yengye yani
odwan bewu nase onnwu a yennfre no odwan funu

Nkokora ne mmerewa moma yengye yani
Nkokora ne mmerewa moma yengye yani
Nkokora ne mmerewa moma yengye yani
Nkokora ne mmerewa moma yengye yani

Metaa mete se, mmrantee na wogye wani
nanso wose sen, nkokoraa yenya bia a ennye
metaa mete se, mmaayewa na wogye wani
nanso wose sen, mmerewa yenya bia ennye

Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"

Metaa mete se, mmrantee na wogye wani
nanso wose sen, nkokoraa yenya bia a ennye
metaa mete se, mmaayewa na wogye wani
nanso wose sen, mmerewa yenya bia ennye

Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"

la la la la, la la la-la-la la la
la la la la, la la- Come on everybody
la la la la, la la la la la la
la la la la, la la la la la la
la la la la, la la la la la la
la la la la, la la la la la la

Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
Nkontronfi nkokora yate asi "Town"
mmerewa mese mommra ma yen "boogie down"
"""


class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


class Quantizer:
    max_length_in_minutes = 60
    def __init__(self, quantizer: list[Quantize_Type]):
        self.to_quantize = bool(quantizer)
        self.quantized_points: dict[float, str] = {}

        if not self.to_quantize:
            self.quantizer = []
            return

        end_quant_state: Quantize_Type = {
            'BPM':1,
            'quantization':1,
            'start':60*self.max_length_in_minutes
        }
        self.quantizer = sorted(quantizer + [end_quant_state], key=lambda x:x['start'])

        for band, next_band in zip(self.quantizer, self.quantizer[1:]):
            band_length_time = next_band['start'] - band['start']
            band_total_ticks = band_length_time * band['quantization'] * band['BPM'] / 60
            for i in range(int(band_total_ticks)):
                i_time = band['start'] + 60*i/band['BPM']/band['quantization']
                i_equation = f"{band['start']} + 60*{i}/{band['BPM']}/{band['quantization']}"
                i_equation = i_equation.removeprefix('0 + ').removesuffix('/1').removesuffix('/1')

                self.quantized_points[i_time] = i_equation


    def get_band(self, time: float) -> Quantize_Type | None:
        if not self.to_quantize:
            return None

        for band in reversed(self.quantizer):
            if time >= band['start']:
                return band

        return None


    def get_tick(self, time: float) -> int | None:
        if not self.to_quantize:
            return None

        band = self.get_band(time)

        if band is None:
            return None

        band_time = time - band['start']
        return int(band_time * band['BPM'] * band['quantization'] / 60)


    def quantize(self, point: float) -> str | None:
        if not self.to_quantize:
            return None
        return self.quantized_points[min(self.quantized_points.keys(), key=lambda x:abs(x-point))]


    @staticmethod
    def eval(point: str | float) -> float:
        if isinstance(point, float | int):
            return point

        binOps = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.Mod: operator.mod
        }

        node = ast.parse(point, mode='eval')  # type: ignore

        def _eval(node):
            if isinstance(node, ast.Expression):
                return _eval(node.body)
            elif isinstance(node, ast.Constant):
                return node.value
            elif isinstance(node, ast.BinOp):
                return binOps[type(node.op)](_eval(node.left), _eval(node.right))
            else:
                raise Exception('Unsupported type {}'.format(node))

        return _eval(node.body)  # type: ignore

    def __bool__(self):
        return self.to_quantize

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, Quantizer):
            return False
        if bool(self) != bool(value):
            return False
        return self.quantizer == value.quantizer



@dataclass
class Lyric:
    time: float
    text: str
    raw_time: str | None
    special: bool = False


class Lyrics:
    INSTRUMENTAL_CUTOFF = 5

    def __init__(self, settings: Lyric_Settings) -> None:
        self.settings = settings
        self.lyric_filepath = os.path.join(lyric_folder, self.settings['country'] + '.json')
        self.lyrics: list[Lyric] = []
        self.quantizer = Quantizer(self.settings['BPM'] or [])

        if os.path.exists(self.lyric_filepath):
            self._load()

        audio_filepath = os.path.join(audio_folder, self.settings['filename'] or '')
        if self.settings['filename'] == None or not os.path.exists(audio_filepath):
            raise ValueError('missing audiofile')

        pygame.mixer.music.load(audio_filepath)

        if self.settings['song_length'] is None:
            audio = pygame.mixer.Sound(audio_filepath)
            self.settings['song_length'] = audio.get_length()

        self.start_time = None
        self.curr_time = None

        self.queued_lyric: Lyric | None = None


    @property
    def special_len(self) -> int:
        return sum(1 for l in self.lyrics if l.special)


    def _load(self) -> None:
        with open(self.lyric_filepath, encoding='utf8') as f:
            data = json.load(f)

            # assert that the provided data matches
            new_settings = {
                k: data['settings'][k] if k in data['settings'] else self.settings[k]
                for k in set(data['settings'].keys()) | set(self.settings.keys())
            }

            for k in new_settings:
                if k in self.settings and self.settings[k] is not None:
                    if new_settings[k] != self.settings[k]:
                        raise ValueError(f'mismatch in settings ({k})')

            self.settings = new_settings

            if 'BPM' in self.settings and not self.quantizer:
                self.quantizer = Quantizer(self.settings['BPM'] or [])

            for lyric_line in data['lyrics']:
                if 'time' not in lyric_line:
                    lyric_line['time'] = self.quantizer.eval(lyric_line['raw_time'])
                lyric = Lyric(**lyric_line)
                self.lyrics.append(lyric)


    def play(self):
        pygame.mixer.music.play()
        self.start_time = time.time()
        self.curr_time = 0

        i = 0
        ticker = 0

        while i < len(self):
            curr_time = time.time() - self.start_time
            curr_tick = self.quantizer.get_tick(curr_time)
            if curr_tick and curr_tick % 4 != ticker:
                ticker = curr_tick % 4
                print(r'-\|/'[ticker], end='\b', flush=True)

            if curr_time > self.lyrics[i].time:
                print(bcolors.HEADER + self.lyrics[i].text + bcolors.ENDC)
                i += 1

            time.sleep(0.01)


    def save(self):
        output_json: dict[str, Any] = {
            'settings': self.settings,
        }
        output_json['lyrics'] = []

        for lyric in self.lyrics:
            output_json['lyrics'].append(asdict(lyric))

        with open(self.lyric_filepath, 'w', newline='', encoding='utf8') as f:
            json.dump(output_json, f, indent=2, ensure_ascii=False)

    def append(self, lyric_text: str, special: bool = False) -> None:
        assert self.start_time

        curr_time = time.time() - self.start_time
        curr_tick = self.quantizer.quantize(curr_time)

        if curr_tick:
            curr_time = self.quantizer.eval(curr_tick)

        if self.queued_lyric:
            assert self.queued_lyric.text == 'QUIET'
            if self.queued_lyric.time - curr_time > self.INSTRUMENTAL_CUTOFF:
                self.queued_lyric.text = 'INSTRUMENTAL'
            else:
                self.queued_lyric.text = 'PAUSE'

            self.lyrics.append(self.queued_lyric)
            if special and lyric_text == 'END':
                return
            self.queued_lyric = None

        lyric = Lyric(curr_time, lyric_text, curr_tick, special)

        if special:
            if lyric_text == 'QUIET':
                self.queued_lyric = lyric
                return
            else:
                lyric.text = f'[{lyric_text}]'

        self.lyrics.append(lyric)

    def __len__(self):
        return len(self.lyrics)

    def _play_ticker(self) -> None:
        pygame.mixer.music.play()
        self.start_time = time.time()
        self.curr_time = 0

        prev_tick = 0
        prev_band = None

        print(r'    /', end='\b', flush=True)
        while True:
            curr_time = time.time() - self.start_time
            curr_tick = self.quantizer.get_tick(curr_time)
            curr_band = self.quantizer.get_band(curr_time)

            print(f'{curr_time:6.2f}', end='\b'*6, flush=True)
            if prev_band != curr_band:
                print('X'*5 + '\b'*5, end='', flush=True)
            if curr_tick and curr_tick != prev_tick:
                print('\b'*5, end='')
                print(f'{int(curr_band["start"]): 3d}' if curr_band else '   ', end='')
                print(' ' + r'-\|/'[curr_tick % 4], end='', flush=True)

                prev_tick = curr_tick
                prev_band = curr_band

            time.sleep(0.01)


pygame.init()

LYRICS = Lyrics(lyric_settings)

LYRIC_LINES = [l for l in LYRIC_TEXT.split('\n') if l.strip()]
LYRIC_LINES = LYRIC_LINES[len(LYRICS) - LYRICS.special_len:]

if ACTION == 'recalc':
    LYRICS.save()
    sys.exit()
elif ACTION == 'test bpm':
    LYRICS._play_ticker()
    sys.exit()

LYRICS.play()


lyric_i = 0
while lyric_i < len(LYRIC_LINES):
    lyric = LYRIC_LINES[lyric_i]

    value = input(bcolors.BOLD + lyric + bcolors.ENDC + ' ')

    if value == 'q':
        LYRICS.append('UNEXPECTED EXIT', special=True)
        LYRICS.save()
        sys.exit()
    elif value == 'e':
        LYRICS.append('QUIET', special=True)
    else:
        lyric_i += 1
        LYRICS.append(lyric)

value = input(bcolors.BOLD + '--- END ---' + bcolors.ENDC + ' ')
LYRICS.append('END', special=True)
LYRICS.save()