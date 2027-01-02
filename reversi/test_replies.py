"""Plays whole games through the view and compares everything the page receives with a recording.

The status, the headers, the cookie and the bytes of the body are compared. A failure means that
the replies changed. Only when that is intended, record again:
UPDATE_REPLIES=1 SECRET_KEY=test python manage.py test reversi.test_replies
"""
import hashlib
import json
import os
import random
from pathlib import Path

from django.test import TestCase
from django.test.client import Client

from .game_cookie import COOKIE_NAME

RECORDING = Path(__file__).with_name('fixtures') / 'replies.json'
GAMES = {'two players': {'mMode': 1}}
for _type, _level in enumerate(('easy', 'normal', 'hard', 'fair')):
    for _player, _color in ((1, 'black'), (2, 'white')):
        GAMES[f'{_color} against the {_level} CPU'] = {'mMode': 0, 'mType': _type, 'mPlayer': _player}
BAD_SETTINGS = ('', 'null', '[]', '{', '{"mMode":2}', '{"mMasuCnt":5}', '{"mMode":"1"}', '{"mMode":1.5}', '{}')
BAD_SQUARES = (('', ''), ('a', '1'), ('1.5', '1'), ('-1', '0'), ('0', '99'), (' 2', '3 '))


def _setting(**changes):
    return json.dumps({
        'mMode': 1, 'mType': 1, 'mPlayer': 1, 'mAssist': 1, 'mGameSpd': 0, 'mEndAnim': 1,
        'mMasuCntMenu': 0, 'mMasuCnt': 6, 'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
        'mEndDrawInterVal': 0, 'mEndInterVal': 0, 'mPlayerColor1': '#000000',
        'mPlayerColor2': '#FFFFFF', 'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000', **changes,
    })


class _Browser:
    """Keeps the cookies, and a digest of all replies."""

    def __init__(self):
        self.client = Client()
        self.digest = hashlib.sha256()
        self.requests = 0

    def post(self, **fields):
        response = self.client.post('/FrontController', fields)
        self.requests += 1
        cookie = response.cookies.get(COOKIE_NAME)
        # The time of expiry moves on, and the id of the session is random.
        sent = None if cookie is None else [
            cookie.value, *((name, cookie[name]) for name in ('path', 'max-age', 'httponly', 'samesite', 'secure'))]
        head = [response.status_code, response['Content-Type'], sent, 'sessionid' in response.cookies]
        self.digest.update(json.dumps(head).encode() + b'\n' + response.content + b'\n')
        return list(response.json()['callbacks'].get('funcs', {}).values())

    def lose_session(self):
        self.client.cookies.pop('sessionid', None)

    def lose_game_cookie(self):
        self.client.cookies.pop(COOKIE_NAME, None)

    def result(self):
        return {'requests': self.requests, 'replies': self.digest.hexdigest()}


class RepliesTests(TestCase):
    def play_game(self, changes):
        browser = _Browser()
        para = _setting(**changes)
        choice = random.Random(5)
        marks = {}
        events = browser.post(func='setSetting', para=para)
        while not any(event['func'] == 'GameResult' for event in events):
            self.assertLess(browser.requests, 150, 'the game does not end')
            for event in events:
                if event['func'] == 'DrawSingle':
                    marks[event['param1'], event['param2']] = event['param4']
            legal = sorted(square for square, mark in marks.items() if mark)
            y, x = choice.choice(legal) if legal else (0, 0)
            if browser.requests == 5:
                browser.lose_session()
            elif browser.requests == 6:
                browser.lose_game_cookie()
            elif browser.requests == 7:
                browser.post(func='redraw')
            elif browser.requests == 8:
                browser.post(func='reversiPlay', y=0, x=99)
            if browser.requests == 10:
                events = browser.post(func='undo')
            elif browser.requests == 12:
                events = browser.post(func='resume', para=para)
            else:
                events = browser.post(func='reversiPlay', y=y, x=x)
        for func in ('redraw', 'reversiPlay', 'undo', 'resume', 'reset'):
            browser.post(func=func, para=para, y=1, x=1)
        return browser.result()

    def refused_commands(self):
        browser = _Browser()
        browser.post()
        for func in ('redraw', 'undo', 'reset', 'unknown'):
            browser.post(func=func)
        browser.post(func='reversiPlay', y=1, x=1)
        for func in ('setSetting', 'resume'):
            for para in BAD_SETTINGS:
                browser.post(func=func, para=para)
        browser.post(func='resume', para=_setting())
        for y, x in BAD_SQUARES:
            browser.post(func='reversiPlay', y=y, x=x)
        browser.post(func='unknown')
        return browser.result()

    def test_the_replies_of_whole_games_are_as_recorded(self):
        state = random.getstate()
        self.addCleanup(random.setstate, state)
        random.seed(17)
        actual = {name: self.play_game(changes) for name, changes in GAMES.items()}
        actual['without a game'] = self.refused_commands()
        if os.environ.get('UPDATE_REPLIES') == '1':
            RECORDING.write_text(json.dumps(actual, indent=2) + '\n', encoding='utf-8')
            self.skipTest('recorded; run again to compare')
        self.assertEqual(actual, json.loads(RECORDING.read_text(encoding='utf-8')))
