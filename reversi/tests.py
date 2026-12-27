import json
import random

from django.test import TestCase, override_settings
from django.test.client import Client

from . import FrontController
from .model import ReversiPlay, ReversiSetting
from .session_state import dump_play, load_play


class SessionStateTests(TestCase):
    def test_cpu_games_match_with_json_round_trips(self):
        cases = [(6, strength, player) for strength in range(3) for player in (1, 2)]
        cases.append((8, 0, 1))
        for size, strength, player in cases:
            without_round_trip = self.play_cpu_game(size, strength, player, False)
            with_round_trip = self.play_cpu_game(size, strength, player, True)
            self.assertEqual(with_round_trip, without_round_trip)

    def play_cpu_game(self, size, strength, player, round_trip):
        random.seed(712367)
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 0
        setting.mType = strength
        setting.mPlayer = player
        setting.mMasuCnt = size
        play.mSetting = setting
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder
        game = play.mReversi
        while game.getGameEndSts() == 0:
            color = play.mCurColor
            legal = [(y, x) for y in range(size) for x in range(size)
                     if game.getMasuStsEna(color, y, x) != 0]
            if legal:
                y, x = random.choice(legal)
            else:
                y, x = 0, 0
            play.reversiPlay(y, x)
            if round_trip:
                play = load_play(json.loads(json.dumps(dump_play(play))))
                play.mDelegate = recorder
                game = play.mReversi
        return list(recorder.callbacks['funcs'].values())

    def test_rejects_corrupt_state(self):
        play = ReversiPlay.ReversiPlay()
        valid = dump_play(play)
        invalid = [None, [], {'version': 2, 'play': valid['play']},
                   {'version': True, 'play': valid['play']},
                   {'version': 1, 'play': {'Unknown': []}},
                   {'version': 1, 'play': {'ReversiPlay': []}},
                   {'version': 1, 'play': {'ReversiPlay': [None]}}]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                load_play(value)
        play.extra_state = 4
        with self.assertRaises(ValueError):
            dump_play(play)
        del play.extra_state
        play.mDelegate = FrontController.FrontController()
        self.assertIsNone(load_play(json.loads(json.dumps(dump_play(play)))).mDelegate)

    def test_view_restores_board_and_discards_invalid_or_legacy_state(self):
        client = Client()
        setting = {
            'mMode': 1, 'mType': 2, 'mPlayer': 1, 'mAssist': 1,
            'mGameSpd': 1, 'mEndAnim': 1, 'mMasuCntMenu': 1, 'mMasuCnt': 8,
            'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
            'mEndDrawInterVal': 0, 'mEndInterVal': 0,
            'mPlayerColor1': '#000000', 'mPlayerColor2': '#FFFFFF',
            'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000',
        }
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(setting)})
        client.post('/FrontController', {'func': 'reset'})
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        response = client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 3})
        self.assertEqual(response.status_code, 200)
        calls = list(response.json()['callbacks']['funcs'].values())
        self.assertTrue(any(call.get('func') == 'DrawSingle'
                            and (call.get('param1'), call.get('param2')) == (2, 3)
                            for call in calls))
        self.assertEqual(client.session['rvPlay']['version'], 1)
        self.assertEqual(json.loads(json.dumps(client.session['rvPlay'])), client.session['rvPlay'])

        for broken in ('old pickle', {'version': 1, 'play': {'Unknown': []}}):
            session = client.session
            session['rvPlay'] = broken
            session.save()
            response = client.post('/FrontController', {'func': 'reset'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.session['rvPlay']['version'], 1)

    @override_settings(STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage')
    def test_index_renders(self):
        self.assertEqual(Client().get('/').status_code, 200)
