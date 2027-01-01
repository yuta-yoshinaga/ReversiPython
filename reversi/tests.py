import http.client
import json
import random
import os
import re
import socket
import subprocess
import sys
import time
from unittest import mock

from django.test import TestCase, override_settings
from django.test.client import Client

from . import FrontController
from .model import ReversiPlay, ReversiSetting
from .game_cookie import decode_game
from .session_state import dump_play, load_play

SETTING = {
    'mMode': 1, 'mType': 2, 'mPlayer': 1, 'mAssist': 1,
    'mGameSpd': 1, 'mEndAnim': 1, 'mMasuCntMenu': 1, 'mMasuCnt': 8,
    'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
    'mEndDrawInterVal': 0, 'mEndInterVal': 0,
    'mPlayerColor1': '#000000', 'mPlayerColor2': '#FFFFFF',
    'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000',
}


class VersionEndpointTests(TestCase):
    def assert_version_response(self, expected):
        response = self.client.get('/version')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, (expected + '\n').encode())
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertNotIn('Set-Cookie', response)
        self.assertNotIn('sessionid', self.client.cookies)

    def test_returns_render_commit_without_creating_session_or_cookie(self):
        with mock.patch.dict(os.environ, {'RENDER_GIT_COMMIT': 'a' * 40}):
            self.assert_version_response('a' * 40)

    def test_returns_unknown_when_render_commit_is_missing_or_empty(self):
        with mock.patch.dict(os.environ):
            os.environ.pop('RENDER_GIT_COMMIT', None)
            self.assert_version_response('unknown')
        with mock.patch.dict(os.environ, {'RENDER_GIT_COMMIT': ''}):
            self.assert_version_response('unknown')


class SessionStateTests(TestCase):
    def test_play_api_exposes_moves_and_redraw_undo_resume_result_events(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder

        self.assertTrue(play.canContinue(setting))
        self.assertFalse(play.ended())
        play.play(1, 3)
        names = [event['func'] for event in recorder.callbacks['funcs'].values()]
        self.assertIn('LastMove', names)
        self.assertEqual(names[-1], 'Moves')
        emitted = list(recorder.callbacks['funcs'].values())
        last_move = next(event for event in emitted if event['func'] == 'LastMove')
        self.assertEqual((last_move['param1'], last_move['param2']), (1, 3))
        self.assertEqual(emitted[-1]['param1'], '1d2')
        self.assertEqual(emitted[-1]['param2'], '1')
        self.assertEqual(play.moves(), [(1, 3)])
        play.undo()
        self.assertEqual(play.moves(), [])

    def test_two_player_undo_after_pass_keeps_one_move_and_turn(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        snapshots = []
        for move in '31 43 54 53 44 45 24 55'.split():
            snapshots.append(([row[:6] for row in play.mReversi.getmMasuSts()[:6]], play.mCurColor))
            play.play(int(move[0]), int(move[1]))
        for expected_board, expected_turn in reversed(snapshots):
            play.undo()
            self.assertEqual([row[:6] for row in play.mReversi.getmMasuSts()[:6]], expected_board)
            self.assertEqual(play.mCurColor, expected_turn)
        self.assertEqual(play.moves(), [])

    def test_undo_state_survives_session_round_trip_and_reset_clears_it(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        play.play(1, 3)
        play.undo()
        self.assertTrue(play.undone)
        restored = load_play(json.loads(json.dumps(dump_play(play))))
        self.assertTrue(restored.undone)
        restored.reset()
        self.assertFalse(restored.undone)

    def test_cpu_result_is_unranked_only_after_undo(self):
        for undone, expected in ((False, (1, 2)), (True, (0, 0))):
            play = ReversiPlay.ReversiPlay()
            setting = ReversiSetting.ReversiSetting()
            setting.mMode = 0
            setting.mType = 2
            setting.mPlayer = 1
            setting.mMasuCnt = 6
            play.mSetting = setting
            play.reset()
            recorder = FrontController.FrontController()
            play.mDelegate = recorder
            if undone:
                random.seed(23)
                play.play(1, 3)
                play.undo()
                self.assertTrue(play.undone)
            play.reversiPlayEnd()
            result = next(event for event in recorder.callbacks['funcs'].values()
                          if event['func'] == 'GameResult')
            self.assertEqual((result['param2'], result['param3']), expected)
            message = next(event for event in recorder.callbacks['funcs'].values()
                           if event['func'] == 'ViewMsgDlg')['param2']
            self.assertEqual('戦績には数えません' in message, undone)

    def test_end_animation_emits_empty_last_move_marker(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mEndAnim = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder
        play.reversiPlayEnd()
        last_move = [event for event in recorder.callbacks['funcs'].values()
                     if event['func'] == 'LastMove'][-1]
        self.assertEqual((last_move['param1'], last_move['param2']), (-1, -1))

    def test_cpu_second_player_initial_move_has_no_undo(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 0
        setting.mType = 0
        setting.mPlayer = 2
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder
        self.assertEqual(len(play.moves()), 1)
        play.sendMoves()
        moves_event = next(event for event in recorder.callbacks['funcs'].values()
                           if event['func'] == 'Moves')
        self.assertEqual(moves_event['param2'], '')
        play.undo()
        self.assertEqual(len(play.moves()), 1)

    def test_cpu_undo_replays_to_human_turn_and_replay_rejects_bad_inputs(self):
        random.seed(23)
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 0
        setting.mType = 0
        setting.mPlayer = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        point = play.mReversi.getPoint(1, 0)
        play.play(point.getY(), point.getX())
        self.assertEqual(play.mReversi.getHistoryCnt(), 2)
        play.undo()
        self.assertEqual(play.mReversi.getHistoryCnt(), 0)
        for bad_setting, moves in ((setting, [(0, 0)]), (setting, [(2, 4)])):
            with self.assertRaises(ValueError):
                ReversiPlay.ReversiPlay.replayReversiPlay(bad_setting, moves)
        setting.mType = 4
        with self.assertRaises(ValueError):
            ReversiPlay.ReversiPlay.replayReversiPlay(setting, [])

    def test_odd_board_replay_and_undo(self):
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 7
        source = ReversiPlay.ReversiPlay()
        source.mSetting = setting
        source.reset()
        point = source.mReversi.getPoint(1, 0)
        moves = [(point.getY(), point.getX())]
        replayed = ReversiPlay.ReversiPlay.replayReversiPlay(setting, moves)
        self.assertEqual((replayed.mReversi.getmMasuCnt(), replayed.moves()), (7, moves))
        replayed.undo()
        self.assertEqual((replayed.mReversi.getmMasuCnt(), replayed.moves()), (7, []))

    def test_strong_cpu_beats_the_normal_one(self):
        wins = 0
        for game in range(10):
            strong = 1 if game < 5 else 2
            random.seed(90_210 + game)
            play = ReversiPlay.ReversiPlay()
            play.mSetting.mMode = 1
            play.mSetting.mAssist = 0
            play.mSetting.mMasuCnt = 8
            play.reset()
            board = play.mReversi
            color = 1
            while board.getGameEndSts() == 0:
                if board.getColorEna(color) == 0:
                    play.mSetting.mType = 2 if color == strong else 1
                    self.assertEqual(play.reversiPlayCpu(color, 1), 1)
                color = 3 - color
            wins += board.getBetCnt(strong) > board.getBetCnt(3 - strong)
        self.assertGreaterEqual(wins, 8)

    def test_terminal_undo_preserves_state_and_resends_result(self):
        play = ReversiPlay.ReversiPlay()
        play.mSetting = ReversiSetting.ReversiSetting()
        play.mSetting.mMode = 1
        play.mSetting.mMasuCnt = 6
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder
        play.mReversi.setMasuStsForcibly(1, 0, 0)
        play.mGameEndSts = 1
        play.reversiPlayEnd()
        before = ([row[:6] for row in play.mReversi.getmMasuSts()[:6]], play.moves(), play.mGameEndSts)
        recorder.callbacks['funcs'].clear()
        play.undo()
        self.assertEqual(([row[:6] for row in play.mReversi.getmMasuSts()[:6]], play.moves(), play.mGameEndSts), before)
        events = list(recorder.callbacks['funcs'].values())
        self.assertTrue(any(event['func'] == 'GameResult' for event in events))
        moves_event = next(event for event in events if event['func'] == 'Moves')
        self.assertEqual(moves_event['param2'], '')

    def test_cpu_games_match_with_json_round_trips(self):
        cases = [(size, strength, player) for size in (6, 7, 8)
                 for strength in range(4) for player in (1, 2)]
        for size, strength, player in cases:
            for end_anim in (0, 1):
                without_round_trip = self.play_cpu_game(size, strength, player, False, end_anim)
                with_round_trip = self.play_cpu_game(size, strength, player, True, end_anim)
                self.assertEqual(with_round_trip, without_round_trip)

    def play_cpu_game(self, size, strength, player, round_trip, end_anim=1):
        random.seed(712367)
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 0
        setting.mType = strength
        setting.mPlayer = player
        setting.mMasuCnt = size
        setting.mEndAnim = end_anim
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

    def test_two_player_events_match_after_round_trips_and_followup_actions(self):
        for size in (6, 7, 8):
            expected = self.play_two_player_game(size, False)
            actual = self.play_two_player_game(size, True)
            self.assertEqual(actual, expected)

    def play_two_player_game(self, size, round_trip):
        random.seed(9182 + size)
        play = ReversiPlay.ReversiPlay()
        play.mSetting.mMode = 1
        play.mSetting.mMasuCnt = size
        play.mSetting.mEndAnim = size % 2
        play.reset()
        recorder = FrontController.FrontController()
        play.mDelegate = recorder
        game = play.mReversi
        undo_at = size * size // 2
        for turn in range(size * size * 2):
            color = play.mCurColor
            legal = [(y, x) for y in range(size) for x in range(size)
                     if game.getMasuStsEna(color, y, x) != 0]
            y, x = random.choice(legal) if legal else (0, 0)
            play.reversiPlay(y, x)
            if round_trip:
                play = load_play(json.loads(json.dumps(dump_play(play))))
                play.mDelegate = recorder
                game = play.mReversi
            if turn == undo_at:
                play.undo()
                if round_trip:
                    play = load_play(json.loads(json.dumps(dump_play(play))))
                    play.mDelegate = recorder
                    game = play.mReversi
            if game.getGameEndSts() != 0:
                break
        play.redraw()
        play.undo()
        play.reset()
        play.redraw()
        return list(recorder.callbacks['funcs'].values())

    def test_rejects_corrupt_state(self):
        play = ReversiPlay.ReversiPlay()
        play.reset()
        valid = dump_play(play)
        invalid = [None, [], {'version': 1, 'play': valid['play']},
                   {'version': True, 'play': valid['play']},
                   {'version': 1, 'play': {'Unknown': []}},
                   {'version': 1, 'play': {'ReversiPlay': []}},
                   {'version': 1, 'play': {'ReversiPlay': [None]}}]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                load_play(value)
        cells = '0' * 64
        for path, bad_values in {
            ('setting', 'mType'): (4, -1, '1', None), ('setting', 'mMasuCnt'): (True, 5, 21, 9),
            ('setting', 'mEndInterVal'): (-1, 60001), ('setting', 'mBorderColor'): (1, None),
            ('setting',): ({}, None), ('turn',): (3, True), ('end',): (2, '0'), ('lock',): (-1, None),
            ('undone',): (0, None), ('board',): ({}, cells),
            ('board', 'board'): (None, cells[1:], cells[1:] + '3', cells[1:] + '\uff11', [0] * 64),
            ('board', 'old'): (cells + '0', 0),
            ('board', 'moves'): (None, [[1, 2]], [[3, 2, 4]], [[1, 8, 0]], [[1, 0, -1]], [[1, 2, '4']],
                                 [[1, 2, 4]] * 65),
        }.items():
            for bad in bad_values:
                corrupt = json.loads(json.dumps(valid))
                target = corrupt['play']
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = bad
                with self.subTest(path=path, bad=bad), self.assertRaises(ValueError):
                    load_play(corrupt)
        self.assertEqual(dump_play(load_play(json.loads(json.dumps(valid)))), valid)
        play.mGameEndSts = 2
        with self.assertRaises(ValueError):
            dump_play(play)
        play.mGameEndSts = 0
        play.mDelegate = FrontController.FrontController()
        self.assertIsNone(load_play(json.loads(json.dumps(dump_play(play)))).mDelegate)

    def test_view_restores_board_and_discards_invalid_or_legacy_state(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        client.post('/FrontController', {'func': 'reset'})
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        response = client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 3})
        self.assertEqual(response.status_code, 200)
        calls = list(response.json()['callbacks']['funcs'].values())
        self.assertTrue(any(call.get('func') == 'DrawSingle'
                            and (call.get('param1'), call.get('param2')) == (2, 3)
                            for call in calls))
        self.assertEqual(client.session['rvPlay']['version'], 2)
        self.assertEqual(json.loads(json.dumps(client.session['rvPlay'])), client.session['rvPlay'])

        for broken in ('old pickle', {'version': 1, 'play': {'Unknown': []}}):
            session = client.session
            session['rvPlay'] = broken
            session.save()
            client.cookies.pop('reversi-game', None)
            self.assertEqual(client.post('/FrontController', {'func': 'reset'}).status_code, 409)
            response = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.session['rvPlay']['version'], 2)

    def test_game_cookie_restores_a_lost_session_and_tracks_moves(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        cookie = client.cookies['reversi-game'].value
        client.cookies.pop('sessionid', None)
        restored = client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 3})
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(load_play(client.session['rvPlay']).moves(), [(2, 4), (2, 3)])
        self.assertEqual(client.cookies['reversi-game'].value[:2], '2.')
        self.assertNotEqual(cookie, client.cookies['reversi-game'].value)
        self.assertEqual(client.post('/FrontController', {'func': 'undo'}).status_code, 200)
        self.assertTrue(load_play(client.session['rvPlay']).undone)
        client.cookies.pop('sessionid', None)
        self.assertEqual(client.post('/FrontController', {'func': 'redraw'}).status_code, 200)
        self.assertTrue(load_play(client.session['rvPlay']).undone)
        self.assertEqual(client.post('/FrontController', {'func': 'resume', 'para': json.dumps(SETTING)}).status_code, 200)

    def test_bad_game_cookies_are_conflicts(self):
        valid = '2.1.2.1.1.1.0.8.0.24'
        client = Client()
        client.cookies['reversi-game'] = valid
        self.assertEqual(client.post('/FrontController', {'func': 'redraw'}).status_code, 200)
        malformed = [
            'x' * 1000, '1.1.2.1.1.1.0.8.0.24', '2.1.2.1.1.1.0.8.0',
            '2.1.2.1.1.1.0.8.0.24.0', '2.2.2.1.1.1.0.8.0.24',
            '2.1.4.1.1.1.0.8.0.24', '2.1.2.3.1.1.0.8.0.24',
            '2.1.2.1.2.1.0.8.0.24', '2.1.2.1.1.3.0.8.0.24',
            '2.1.2.1.1.1.2.8.0.24', '2.1.2.1.1.1.0.5.0.24',
            '2.1.2.1.1.1.0.21.0.24', '2.1.2.1.1.1.0.8.2.24',
            '2.-1.2.1.1.1.0.8.0.24', '2.%EF%BC%91.2.1.1.1.0.8.0.24',
            '2.1.2.1.1.1.0.8.0.2', '2.1.2.1.1.1.0.8.0.2A',
            '2.1.2.1.1.1.0.8.0.2!',
            '2.1.2.1.1.1.0.8.0.28', '2.1.2.1.1.1.0.8.0.25',
            '2.1.2.1.1.1.0.8.0.22', '2.0.2.1.1.1.0.8.0.24', '',
        ]
        for value in malformed:
            for command in ('redraw', 'undo', 'reset', 'reversiPlay'):
                with self.subTest(value=value, command=command):
                    client = Client()
                    client.cookies['reversi-game'] = value
                    response = client.post('/FrontController', {'func': command, 'y': 2, 'x': 4})
                    self.assertEqual(response.status_code, 409)
                    self.assertNotIn('reversi-game', response.cookies)
        from .game_cookie import decode_game
        with self.assertRaises(ValueError):
            decode_game('2.１.2.1.1.1.0.8.0.24')

    def test_cookie_rejects_a_sequence_that_already_ended(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 6
        play.mSetting = setting
        play.reset()
        for _ in range(100):
            if play.ended():
                break
            color = play.mCurColor
            move = next(((y, x) for y in range(6) for x in range(6)
                         if play.mReversi.getMasuStsEna(color, y, x)), (0, 0))
            play.reversiPlay(*move)
        self.assertTrue(play.ended())
        moves = ''.join(f'{y}{x}' for y, x in play.moves())
        from .game_cookie import decode_game
        with self.assertRaises(ValueError):
            decode_game(f'2.1.2.1.1.1.0.6.0.{moves}')
        self.assertEqual(decode_game(f'2.1.2.1.1.1.0.6.0.{moves[:-2]}').moves(), play.moves()[:-1])

    def test_game_cookie_attributes_and_session_precedence(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        cookie = client.cookies['reversi-game']
        self.assertEqual(cookie['path'], '/FrontController')
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')
        self.assertEqual(cookie['max-age'], 2592000)
        self.assertEqual(client.cookies['sessionid']['max-age'], 1209600)
        session_moves = load_play(client.session['rvPlay']).moves()
        client.cookies['reversi-game'] = 'bad'
        self.assertEqual(client.post('/FrontController', {'func': 'redraw'}).status_code, 200)
        self.assertEqual(load_play(client.session['rvPlay']).moves(), session_moves)

    def test_cookie_size_on_a_twenty_by_twenty_endgame(self):
        play = ReversiPlay.ReversiPlay()
        setting = ReversiSetting.ReversiSetting()
        setting.mMode = 1
        setting.mMasuCnt = 20
        play.mSetting = setting
        play.reset()
        while not play.ended() and len(play.moves()) < 320:
            color = play.mCurColor
            legal = next(((y, x) for y in range(20) for x in range(20)
                          if play.mReversi.getMasuStsEna(color, y, x)), None)
            play.play(*(legal if legal else (0, 0)))
        from .game_cookie import decode_game, encode_game
        cookie = encode_game(play)
        self.assertTrue(any(y >= 16 for y, _ in play.moves()))
        self.assertTrue(any(x >= 16 for _, x in play.moves()))
        self.assertLessEqual(len(cookie), 1000)
        restored = decode_game(cookie)
        self.assertEqual(restored.moves(), play.moves())
        self.assertEqual([[restored.mReversi.getMasuSts(y, x) for x in range(20)] for y in range(20)],
                         [[play.mReversi.getMasuSts(y, x) for x in range(20)] for y in range(20)])
        self.assertEqual(restored.mCurColor, play.mCurColor)

    def test_game_cookie_round_trips_supported_board_sizes(self):
        from .game_cookie import decode_game, encode_game
        for size in (6, 7, 8, 16):
            with self.subTest(size=size):
                play = ReversiPlay.ReversiPlay()
                setting = ReversiSetting.ReversiSetting()
                setting.mMode = 1
                setting.mMasuCnt = size
                play.mSetting = setting
                play.reset()
                for _ in range(20):
                    point = play.mReversi.getPoint(play.mCurColor, 0)
                    play.play(point.getY(), point.getX())
                self.assertEqual(len(play.moves()), 20)
                cookie = encode_game(play)
                restored = decode_game(cookie)
                self.assertEqual(restored.moves(), play.moves())
                self.assertEqual([[restored.mReversi.getMasuSts(y, x) for x in range(size)] for y in range(size)],
                                 [[play.mReversi.getMasuSts(y, x) for x in range(size)] for y in range(size)])
                self.assertEqual(restored.mCurColor, play.mCurColor)

    def test_game_cookie_is_deleted_for_an_ended_game(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        ended = load_play(client.session['rvPlay'])
        ended.mGameEndSts = 1
        session = client.session
        session['rvPlay'] = dump_play(ended)
        session.save()
        response = client.post('/FrontController', {'func': 'redraw'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies['reversi-game']['max-age'], 0)

    def test_restored_move_uses_game_speed_intervals(self):
        client = Client()
        fast = dict(SETTING, mGameSpd=0, mPlayCpuInterVal=999, mPlayDrawInterVal=999)
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(fast)})
        client.cookies.pop('sessionid', None)
        response = client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        self.assertEqual(response.status_code, 200)
        restored = load_play(client.session['rvPlay'])
        self.assertEqual(restored.mSetting.mPlayCpuInterVal, 0)
        self.assertEqual(restored.mSetting.mPlayDrawInterVal, 0)

    def test_every_move_without_a_saved_game_is_a_conflict(self):
        # Another client for each square: none of them has a game.
        statuses = {(y, x): Client().post('/FrontController', {'func': 'reversiPlay', 'y': y, 'x': x}).status_code
                    for y in range(20) for x in range(20)}
        self.assertEqual({square for square, status in statuses.items() if status != 409}, set())

    def test_resume_redraw_and_undo_commands(self):
        client = Client()
        start = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        self.assertEqual(start.status_code, 200)
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        resumed = client.post('/FrontController', {'func': 'resume', 'para': json.dumps(SETTING)})
        self.assertEqual(resumed.status_code, 200)
        self.assertTrue(any(call['func'] == 'LastMove' and call['param1'] == 2 and call['param2'] == 4
                            for call in resumed.json()['callbacks']['funcs'].values()))
        self.assertEqual(client.post('/FrontController', {'func': 'undo'}).status_code, 200)
        self.assertEqual(client.post('/FrontController', {'func': 'redraw'}).status_code, 200)
        self.assertEqual(Client().post('/FrontController', {'func': 'undo'}).status_code, 409)
        self.assertEqual(Client().post('/FrontController', {'func': 'redraw'}).status_code, 409)

    def test_first_visit_with_the_default_setting_starts_a_game(self):
        client = Client()
        response = client.post('/FrontController', {'func': 'resume', 'para': '{}'})
        self.assertEqual(response.status_code, 200)
        stones = [(call['param1'], call['param2']) for call in response.json()['callbacks']['funcs'].values()
                  if call['func'] == 'DrawSingle' and call['param3']]
        self.assertEqual(sorted(set(stones)), [(3, 3), (3, 4), (4, 3), (4, 4)])
        self.assertEqual(load_play(client.session['rvPlay']).mCurColor, 1)
        self.assertEqual(client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4}).status_code, 200)

    def test_resume_changes_in_game_settings_without_restarting(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        before = load_play(client.session['rvPlay'])
        before_board = [row[:] for row in before.mReversi.getmMasuSts()]
        before_turn = before.mCurColor
        before_undone = before.undone
        for changed in (dict(SETTING, mAssist=0), dict(SETTING, mGameSpd=2), dict(SETTING, mEndAnim=0)):
            with self.subTest(changed=changed):
                response = client.post('/FrontController', {'func': 'resume', 'para': json.dumps(changed)})
                self.assertEqual(response.status_code, 200)
                resumed = load_play(client.session['rvPlay'])
                self.assertEqual(resumed.moves(), [(2, 4)])
                self.assertEqual(resumed.mReversi.getmMasuSts(), before_board)
                self.assertEqual(resumed.mCurColor, before_turn)
                self.assertEqual(resumed.undone, before_undone)
                self.assertEqual(resumed.mSetting.mAssist, changed['mAssist'])
                self.assertEqual(resumed.mSetting.mGameSpd, changed['mGameSpd'])
                self.assertEqual(resumed.mSetting.mEndAnim, changed['mEndAnim'])
                self.assertEqual(resumed.mSetting.mPlayDrawInterVal, {0: 0, 1: 50, 2: 100}[changed['mGameSpd']])
                self.assertEqual(resumed.mSetting.mPlayCpuInterVal, {0: 0, 1: 500, 2: 1000}[changed['mGameSpd']])
                expected_interval = {0: 1000, 1: 3000, 2: 6000}[changed['mGameSpd']] // 64
                self.assertEqual(resumed.mSetting.mEndDrawInterVal, expected_interval)
                draws = [call for call in response.json()['callbacks']['funcs'].values()
                         if call['func'] == 'DrawSingle']
                self.assertEqual(any(call['param4'] for call in draws), changed['mAssist'] == 1)
                cookie_play = decode_game(client.cookies['reversi-game'].value)
                self.assertEqual(cookie_play.mSetting.mAssist, changed['mAssist'])
                self.assertEqual(cookie_play.mSetting.mGameSpd, changed['mGameSpd'])
                self.assertEqual(cookie_play.mSetting.mEndAnim, changed['mEndAnim'])
                self.assertEqual(cookie_play.mSetting.mEndDrawInterVal, expected_interval)

    def test_resume_restarts_after_game_identity_changes_or_game_ends(self):
        for field, value in (('mMode', 0), ('mType', 1), ('mPlayer', 2), ('mMasuCnt', 6)):
            with self.subTest(field=field):
                client = Client()
                client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
                client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
                response = client.post('/FrontController', {'func': 'resume', 'para': json.dumps(dict(SETTING, **{field: value}))})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(load_play(client.session['rvPlay']).moves(), [])

        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        ended = load_play(client.session['rvPlay'])
        ended.mGameEndSts = 1
        session = client.session
        session['rvPlay'] = dump_play(ended)
        session.save()
        response = client.post('/FrontController', {'func': 'resume', 'para': json.dumps(dict(SETTING, mAssist=0))})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(load_play(client.session['rvPlay']).ended())

    def test_resume_from_cookie_keeps_game_when_settings_change(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        client.post('/FrontController', {'func': 'reversiPlay', 'y': 2, 'x': 4})
        cookie = client.cookies['reversi-game'].value
        client.cookies.pop('sessionid', None)
        response = client.post('/FrontController', {'func': 'resume', 'para': json.dumps(dict(SETTING, mAssist=0, mGameSpd=2))},
                               HTTP_COOKIE=f'reversi-game={cookie}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(load_play(client.session['rvPlay']).moves(), [(2, 4)])

    def test_end_animation_interval_is_bounded_by_speed_and_board_size(self):
        for speed, limit in ((0, 1000), (1, 3000), (2, 6000)):
            for size in (6, 8, 16, 20):
                with self.subTest(speed=speed, size=size):
                    play = ReversiPlay.ReversiPlay()
                    setting = ReversiSetting.ReversiSetting()
                    setting.mMode, setting.mMasuCnt, setting.mGameSpd = 1, size, speed
                    setting.mEndDrawInterVal = 100
                    play.mSetting = setting
                    recorder = FrontController.FrontController()
                    play.mDelegate = recorder
                    play.reset()
                    for i in range(size * size):
                        play.mReversi.setMasuStsForcibly(1, i // size, i % size)
                    recorder = FrontController.FrontController()
                    play.mDelegate = recorder
                    play.reversiPlayEnd()
                    total = sum(event['param1'] for event in recorder.callbacks['funcs'].values()
                                 if event['func'] == 'Wait')
                    self.assertGreater(total, setting.mEndInterVal)
                    self.assertLessEqual(total, limit + setting.mEndInterVal)

    def test_refused_command_starts_no_game(self):
        client = Client()
        for command in ({'func': 'reset'}, {'func': 'reversiPlay', 'y': 8, 'x': 9}, {'func': 'reset'}):
            with self.subTest(command=command):
                response = client.post('/FrontController', command)
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json(), {'auth': '', 'callbacks': {}})
                self.assertNotIn('rvPlay', client.session)
        for command in ({'func': 'setSetting', 'para': json.dumps(SETTING)}, {'func': 'reset'},
                        {'func': 'reversiPlay', 'y': 2, 'x': 4}):
            with self.subTest(command=command):
                self.assertEqual(client.post('/FrontController', command).status_code, 200)

    @override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                                  'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
    def test_shared_page_renders_legacy_options_and_csrf_protected_post(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('<div id="reversi"></div>', html)
        self.assertIn("dialect: 'legacy'", html)
        self.assertIn("features: ['resume', 'redraw', 'undo', 'changeSettings', 'Moves', 'GameResult', 'Type3']", html)
        self.assertIn("storage: 'python'", html)
        self.assertIn("assets: '/static/reversi/'", html)
        token_match = re.search(r"'X-CSRFToken': '([^']+)'", html)
        self.assertIsNotNone(token_match)
        self.assertIn('csrftoken', client.cookies)
        posted = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)},
                             HTTP_X_CSRFTOKEN=token_match.group(1))
        self.assertEqual(posted.status_code, 200)

    @override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                                  'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
    def test_index_has_social_metadata_and_manifest(self):
        html = Client().get('/').content.decode()
        for tag in (
                '<meta property="og:type" content="website">',
                '<meta property="og:title" content="Reversi">',
                '<meta property="og:description" content="CPU や友だちと遊べるリバーシ。強さ、盤の大きさ、色を選べます。">',
                '<meta property="og:image" content="https://reversipython.onrender.com/static/reversi/images/preview.png">',
                '<meta name="twitter:card" content="summary_large_image">',
                '<link rel="manifest" href="/static/manifest.json">',
        ):
            with self.subTest(tag=tag):
                self.assertIn(tag, html)

    def test_set_setting_alone_draws_all_64_initial_squares_and_four_stones(self):
        response = Client().post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        self.assertEqual(response.status_code, 200)
        calls = list(response.json()['callbacks']['funcs'].values())
        draws = [call for call in calls if call.get('func') == 'DrawSingle']
        squares = {(call['param1'], call['param2']) for call in draws}
        self.assertEqual(len(squares), 64)
        stones = {(call['param1'], call['param2']): call['param3'] for call in draws if call['param3']}
        self.assertEqual(stones, {(3, 3): 1, (3, 4): 2, (4, 3): 2, (4, 4): 1})

    @override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                                  'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
    def test_index_renders(self):
        self.assertEqual(Client().get('/').status_code, 200)


class DeploymentConfigurationTests(TestCase):
    def run_settings(self, code, env=None, local_settings=''):
        script = (
            "import sys, types\n"
            "module = types.ModuleType('reversiPython.local_settings')\n"
            "module.__package__ = 'reversiPython'\n"
            "sys.modules['reversiPython.local_settings'] = module\n"
            + local_settings +
            "import django; django.setup()\n"
            + code + '\n'
        )
        child_env = os.environ.copy()
        child_env.pop('SECRET_KEY', None)
        child_env.pop('CSRF_TRUSTED_ORIGINS', None)
        child_env.update(env or {})
        child_env['DJANGO_SETTINGS_MODULE'] = 'reversiPython.settings'
        return subprocess.run([sys.executable, '-c', script], env=child_env,
                              text=True, capture_output=True)

    def test_secret_key_required_without_debug(self):
        result = self.run_settings("from django.conf import settings\nassert settings.SECRET_KEY")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SECRET_KEY', result.stderr)

    def test_environment_secret_key_allows_check(self):
        result = self.run_settings(
            "from django.core.management import call_command\ncall_command('check')",
            {'SECRET_KEY': 'from-environment'},
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_csrf_trusted_origins_are_trimmed_and_empty_values_ignored(self):
        result = self.run_settings(
            "from django.conf import settings\nassert settings.CSRF_TRUSTED_ORIGINS == ['https://one.example', 'https://two.example']",
            {'SECRET_KEY': 'test-key', 'CSRF_TRUSTED_ORIGINS': ' https://one.example, ,https://two.example '},
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cookies_need_https_only_on_an_https_site(self):
        for origins, secure in (('', False), ('http://one.example', False), ('https://one.example', True)):
            with self.subTest(origins=origins):
                result = self.run_settings(
                    "from django.conf import settings\n"
                    "print(settings.SESSION_COOKIE_SECURE, settings.CSRF_COOKIE_SECURE)",
                    {'SECRET_KEY': 'test-key', 'CSRF_TRUSTED_ORIGINS': origins},
                )
                self.assertEqual(result.stdout.split(), [str(secure)] * 2, result.stderr)

    def test_log_level_follows_debug(self):
        for debug, level in ((False, 'INFO'), (True, 'DEBUG')):
            with self.subTest(debug=debug):
                result = self.run_settings(
                    "import logging\nprint(logging.getLevelName(logging.getLogger().level))",
                    {'SECRET_KEY': 'test-key'}, f"module.DEBUG = {debug}\n",
                )
                self.assertEqual(result.stdout.split(), [level], result.stderr)

    def test_an_error_is_logged_and_answered_with_500(self):
        result = self.run_settings(
            "from unittest import mock\n"
            "from django.test import Client\n"
            "with mock.patch('reversi.views.render', side_effect=RuntimeError('broken page')):\n"
            "    print(Client(raise_request_exception=False).get('/').status_code)",
            {'SECRET_KEY': 'test-key'},
        )
        self.assertEqual(result.stdout.split(), ['500'], result.stderr)
        self.assertIn('RuntimeError: broken page', result.stderr)

    def test_an_idle_connection_does_not_block_other_players(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            address = probe.getsockname()
        server = subprocess.Popen(
            [sys.executable, '-m', 'gunicorn.app.wsgiapp', 'wsgi', '--bind', '%s:%d' % address],
            env={**os.environ, 'SECRET_KEY': 'test-key'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(server.wait, 10)
        self.addCleanup(server.terminate)
        for _ in range(100):
            try:
                idle = socket.create_connection(address, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        self.addCleanup(idle.close)
        time.sleep(0.5)  # until the worker has accepted the idle connection
        page = http.client.HTTPConnection(*address, timeout=10)
        self.addCleanup(page.close)
        page.request('GET', '/not-a-page')
        self.assertEqual(page.getresponse().status, 404)


@override_settings(
    CSRF_TRUSTED_ORIGINS=['https://trusted.example'],
    STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
              'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}},
)
class RoutingAndCsrfTests(TestCase):
    def test_admin_and_unknown_paths_are_not_routed(self):
        for path in ('/admin/', '/admin/login/', '/unknown/path', '/robots.txt',
                     '/FrontControllerX', '/FrontController/x'):
            with self.subTest(path=path):
                response = Client().get(path)
                self.assertEqual(response.status_code, 404)
        self.assertEqual(Client().get('/').status_code, 200)

    def test_invalid_commands_and_settings_do_not_change_saved_game(self):
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        saved = client.session['rvPlay']
        invalid_settings = [None, '[]', '{', '[' * 100000, '{"mMode": ' + '1' * 5000 + '}']
        bounds = {'mMode': (0, 1), 'mType': (0, 3), 'mPlayer': (1, 2), 'mAssist': (0, 1),
                  'mGameSpd': (0, 2), 'mEndAnim': (0, 1), 'mMasuCnt': (6, 20)}
        for name, (low, high) in bounds.items():
            invalid_settings.extend([{**SETTING, name: low - 1}, {**SETTING, name: high + 1},
                                     {**SETTING, name: True}, {**SETTING, name: 1.5},
                                     {**SETTING, name: None}, {**SETTING, name: []}])
        for name in ('mPlayCpuInterVal', 'mPlayDrawInterVal', 'mEndDrawInterVal', 'mEndInterVal'):
            invalid_settings.extend([{**SETTING, name: -1}, {**SETTING, name: 60001},
                                     {**SETTING, name: False}, {**SETTING, name: 1.5},
                                     {**SETTING, name: None}, {**SETTING, name: []}])
        invalid_settings.extend([{**SETTING, 'mMasuCntMenu': False},
                                 {**SETTING, 'mMasuCntMenu': 1.5},
                                 {**SETTING, 'mMode': 'not an integer'},
                                 {**SETTING, 'mPlayerColor1': 15},
                                 {**SETTING, 'mPlayerColor1': 'é' * 32 + 'a'}])
        for value in invalid_settings:
            with self.subTest(value=value):
                para = value if isinstance(value, str) else json.dumps(value)
                response = client.post('/FrontController', {'func': 'setSetting', 'para': para})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {'auth': '', 'callbacks': {}})
                self.assertEqual(client.session['rvPlay'], saved)
        for command in ({'func': 'setSetting'}, {'func': 'setSetting', 'para': '[]'},
                        {'func': 'reversiPlay', 'x': 1}, {'func': 'reversiPlay', 'y': 'bad', 'x': 1}):
            with self.subTest(command=command):
                self.assertEqual(client.post('/FrontController', command).status_code, 400)
                self.assertEqual(client.session['rvPlay'], saved)

    def test_unknown_commands_and_non_post_requests(self):
        for method in ('get', 'put'):
            self.assertEqual(getattr(Client(), method)('/FrontController').status_code, 404)
        for command in ({}, {'func': 'unknown'}):
            client = Client()
            response = client.post('/FrontController', command)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {'auth': '', 'callbacks': {'funcs': {}}})
            self.assertNotIn('rvPlay', client.session)

    def test_missing_setting_fields_use_defaults_and_unknown_fields_are_ignored(self):
        client = Client()
        response = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps({'Theme': 'x'})})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['auth'], '[SUCCESS]')
        setting = load_play(client.session['rvPlay']).mSetting
        self.assertEqual(setting.mMasuCnt, ReversiSetting.ReversiSetting().mMasuCnt)
        self.assertEqual(setting.mMode, ReversiSetting.ReversiSetting().mMode)

    def test_setting_numeric_and_color_boundaries_are_accepted(self):
        for size in (6, 20):
            setting = {**SETTING, 'mMasuCnt': size, 'mMasuCntMenu': -900,
                       'mPlayCpuInterVal': 60000, 'mPlayDrawInterVal': 60000,
                       'mEndDrawInterVal': 60000, 'mEndInterVal': 60000,
                       'mPlayerColor1': 'é' * 32}
            for name in ('mMode', 'mType', 'mPlayer', 'mAssist', 'mGameSpd', 'mEndAnim',
                         'mMasuCntMenu', 'mMasuCnt', 'mPlayCpuInterVal', 'mPlayDrawInterVal',
                         'mEndDrawInterVal', 'mEndInterVal'):
                setting[name] = str(setting[name])
            with self.subTest(size=size):
                client = Client()
                response = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(setting)})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['auth'], '[SUCCESS]')

    def test_move_coordinates_validate_before_session_access(self):
        for command in ({'func': 'reversiPlay'}, {'func': 'reversiPlay', 'y': '1.0', 'x': 2},
                        {'func': 'reversiPlay', 'y': '+-1', 'x': 2}, {'func': 'reversiPlay', 'y': '', 'x': 2},
                        {'func': 'reversiPlay', 'y': [], 'x': 2}):
            response = Client().post('/FrontController', command)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json(), {'auth': '', 'callbacks': {}})
        client = Client()
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
        saved = client.session['rvPlay']
        response = client.post('/FrontController', {'func': 'reversiPlay', 'y': -1, 'x': 2})
        self.assertEqual(response.status_code, 200)
        callbacks = response.json()['callbacks']['funcs'].values()
        self.assertTrue(any(call.get('param2') == 'そのマスには置けません。' for call in callbacks))
        self.assertEqual(client.session['rvPlay'], saved)

    def test_out_of_board_moves_do_not_draw_or_change_game_cookie(self):
        for size in (6, 8, 20):
            with self.subTest(size=size):
                client = Client()
                setting = {**SETTING, 'mMasuCnt': size}
                client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(setting)})
                cookie = client.cookies['reversi-game'].value
                for y, x in ((size, 0), (0, size), (size, size)):
                    with self.subTest(y=y, x=x):
                        response = client.post('/FrontController', {'func': 'reversiPlay', 'y': y, 'x': x})
                        self.assertEqual(response.status_code, 200)
                        funcs = response.json()['callbacks']['funcs'].values()
                        self.assertTrue(any(call.get('param2') == 'そのマスには置けません。' for call in funcs))
                        self.assertFalse(any(call.get('func') == 'DrawSingle' for call in funcs))
                        self.assertEqual(client.cookies['reversi-game'].value, cookie)

    def test_csrf_rejects_untrusted_origin_and_accepts_trusted_origin(self):
        client = Client(enforce_csrf_checks=True)
        client.get('/')
        csrf = client.cookies['csrftoken'].value
        payload = {'func': 'setSetting', 'para': json.dumps(SETTING)}
        rejected = client.post('/FrontController', payload,
                               HTTP_ORIGIN='http://evil.example', HTTP_X_CSRFTOKEN=csrf)
        accepted = client.post('/FrontController', payload,
                               HTTP_ORIGIN='https://trusted.example', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(accepted.status_code, 200)
