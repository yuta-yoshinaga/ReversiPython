import http.client
import json
import random
import os
import re
import socket
import subprocess
import sys
import time

from django.test import TestCase, override_settings
from django.test.client import Client

from . import FrontController
from .model import ReversiPlay, ReversiSetting
from .session_state import dump_play, load_play

SETTING = {
    'mMode': 1, 'mType': 2, 'mPlayer': 1, 'mAssist': 1,
    'mGameSpd': 1, 'mEndAnim': 1, 'mMasuCntMenu': 1, 'mMasuCnt': 8,
    'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
    'mEndDrawInterVal': 0, 'mEndInterVal': 0,
    'mPlayerColor1': '#000000', 'mPlayerColor2': '#FFFFFF',
    'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000',
}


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
        client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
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
            self.assertEqual(client.post('/FrontController', {'func': 'reset'}).status_code, 409)
            response = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.session['rvPlay']['version'], 1)

    def test_every_move_without_a_saved_game_is_a_conflict(self):
        # Another client for each square: none of them has a game.
        statuses = {(y, x): Client().post('/FrontController', {'func': 'reversiPlay', 'y': y, 'x': x}).status_code
                    for y in range(20) for x in range(20)}
        self.assertEqual({square for square, status in statuses.items() if status != 409}, set())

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
        self.assertIn('features: []', html)
        self.assertIn("storage: 'python'", html)
        self.assertIn("assets: '/static/reversi/'", html)
        token_match = re.search(r"'X-CSRFToken': '([^']+)'", html)
        self.assertIsNotNone(token_match)
        self.assertIn('csrftoken', client.cookies)
        posted = client.post('/FrontController', {'func': 'setSetting', 'para': json.dumps(SETTING)},
                             HTTP_X_CSRFTOKEN=token_match.group(1))
        self.assertEqual(posted.status_code, 200)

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
        bounds = {'mMode': (0, 1), 'mType': (0, 2), 'mPlayer': (1, 2), 'mAssist': (0, 1),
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
