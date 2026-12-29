"""Browser-level tests for the shared Reversi page and this Django server."""

import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PYTHON = os.environ.get("E2E_PYTHON", os.sys.executable)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LocalServer:
    def __init__(self):
        self.temp = None
        self.process = None
        self.log_path = None

    def start(self, port=None):
        self.temp = tempfile.TemporaryDirectory(prefix="reversi-e2e-")
        self.root = Path(self.temp.name)
        files = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
        ).decode().split("\0")
        for name in filter(None, files):
            if name.startswith(("docs/", "Doxygen/")):
                continue
            source = ROOT / name
            if source.is_file():
                target = self.root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        self.port = port or free_port()
        self.url = f"http://127.0.0.1:{self.port}/"
        env = {**os.environ, "SECRET_KEY": "e2e-only-secret-key", "DJANGO_SETTINGS_MODULE": "reversiPython.settings"}
        for command in ([PYTHON, "manage.py", "collectstatic", "--noinput"], [PYTHON, "manage.py", "migrate"]):
            result = subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True, timeout=20)
            if result.returncode:
                raise RuntimeError(f"{command[1]} failed:\n{result.stdout}\n{result.stderr}")
        self.log_path = self.root / "server.log"
        self.log = self.log_path.open("w+")
        self.process = subprocess.Popen(
            [PYTHON, "-m", "gunicorn.app.wsgiapp", "wsgi", "-b", f"127.0.0.1:{self.port}"],
            cwd=self.root, env=env, stdout=self.log, stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                break
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=.2):
                    return
            except OSError:
                time.sleep(.1)
        self.log.flush()
        raise RuntimeError(f"server did not start within 20 seconds:\n{self.log_path.read_text()}")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if getattr(self, "log", None):
            self.log.close()
        if self.temp:
            self.temp.cleanup()

    def restart(self):
        port = self.port
        self.stop()
        self.start(port)


class BrowserGameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = LocalServer()
        try:
            cls.server.start()
            cls.playwright = sync_playwright().start()
            executable = os.environ.get("E2E_CHROMIUM")
            cls.browser = cls.playwright.chromium.launch(executable_path=executable)
        except BaseException:
            cls.server.stop()
            if getattr(cls, "playwright", None):
                cls.playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.stop()

    def setUp(self):
        self.context = self.browser.new_context(locale="ja-JP", viewport={"width": 1280, "height": 900})
        self.page = self.context.new_page()
        self._listen()
        self.expected_statuses = set()
        self.drop_next_move = False

    def _listen(self):
        self.errors, self.bad_status, self.alerts, self.posts = [], [], [], []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("dialog", self._dialog)
        self.page.on("response", self._response)
        self.page.route("**/*", self._route)

    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors, [], "page JavaScript errors")
        self.assertEqual(self.bad_status, [], "unexpected HTTP errors")
        self.assertEqual(self.alerts, [], "browser alerts")

    def _dialog(self, dialog):
        self.alerts.append(dialog.message)
        dialog.dismiss()

    def _response(self, response):
        if response.request.method == "POST" and response.url.endswith("/FrontController"):
            self.posts.append(response.status)
            if response.status >= 400 and response.status not in self.expected_statuses:
                self.bad_status.append(f"{response.status} {response.url}")
        elif response.status >= 400:
            self.bad_status.append(f"{response.status} {response.url}")

    def _route(self, route):
        if (self.drop_next_move and route.request.method == "POST"
                and route.request.url.endswith("/FrontController")):
            self.drop_next_move = False
            route.fetch()
            route.abort()
        elif route.request.url.startswith(self.server.url):
            route.continue_()
        else:
            route.abort()

    def open_game(self, **settings):
        defaults = {"Mode": 0, "Type": 0, "Player": 1, "Assist": 1, "GameSpd": 0,
                    "EndAnim": 0, "MasuCntMenu": 1, "MasuCnt": 8,
                    "PlayCpuInterVal": 0, "PlayDrawInterVal": 0, "EndDrawInterVal": 0, "EndInterVal": 0,
                    "Theme": "Cerulean", "PlayerColor1": "#000000", "PlayerColor2": "#ffffff",
                    "BackGroundColor": "#00ff00", "BorderColor": "#000000"}
        defaults.update(settings)
        self.page.add_init_script("if (!localStorage.getItem('appSetting-python')) localStorage.setItem('appSetting-python', " + json.dumps(json.dumps(defaults)) + ");")
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            self.page.goto(self.server.url, wait_until="domcontentloaded")
        self.idle()

    def idle(self):
        self.page.locator(".reversi_field").wait_for()
        self.page.wait_for_function("document.querySelector('.reversi_field')?.dataset.busy === 'false'", timeout=20000)

    def mark_count(self):
        return self.page.locator(".cell_back_blue, .cell_back_red").count()

    def play(self, y, x):
        target = self.page.locator(f'.square-wrapper[data-y="{y}"][data-x="{x}"]')
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            target.click()
        self.idle()

    def play_hint(self):
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            self.page.locator(".cell_back_blue, .cell_back_red").first.click()
        self.idle()

    def finish_game(self):
        result = self.page.locator(".game_msg.result")
        for _ in range(40):
            if result.count():
                break
            self.play_hint()
        self.assertIn("ゲーム終了", result.inner_text(timeout=5000))
        scores = [int(n) for n in self.page.locator(".cur_sts_msg").inner_text().replace("プレイヤー1 = ", "").replace("プレイヤー2 = ", "").split()]
        self.assertLessEqual(sum(scores), 36)
        stones = self.page.locator(".stone_black, .stone_white").count()
        self.assertEqual(sum(scores), stones)

    def test_initial_board(self):
        self.open_game()
        self.assertEqual(self.page.locator(".square-wrapper").count(), 64)
        self.assertEqual(self.page.locator(".stone_black, .stone_white").count(), 4)
        self.assertEqual(self.mark_count(), 4)
        self.assertEqual(self.page.locator(".cur_sts_msg").inner_text(), "プレイヤー1 = 2 プレイヤー2 = 2")

    def test_cpu_game_to_the_end(self):
        self.open_game(MasuCntMenu=0, MasuCnt=6)
        self.finish_game()

    def test_cpu_game_to_the_end_on_a_phone(self):
        self.context.close()
        self.context = self.browser.new_context(locale="ja-JP", viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        self.page = self.context.new_page()
        self._listen()
        self.open_game(MasuCntMenu=0, MasuCnt=6)
        self.assertLessEqual(self.page.locator(".board").evaluate("e => e.getBoundingClientRect().right"), 390)
        self.finish_game()

    def test_pass_and_assist_marks(self):
        self.open_game(Mode=1, Assist=1, MasuCntMenu=0, MasuCnt=6)
        for move in "31 43 54 53 44 45 24 55".split():
            self.play(int(move[0]), int(move[1]))
        self.assertTrue(self.page.get_by_text("プレイヤー1はパスです。", exact=True).count())
        marks = sorted(self.page.locator(".cell_back_blue, .cell_back_red").evaluate_all("els => { const q=els.map(e => e.closest('.square-wrapper')); return q.map(e => e.dataset.y + e.dataset.x) }"))
        self.assertEqual(marks, ["11", "13", "21"])

    def test_no_assist_hides_marks(self):
        self.open_game(Mode=1, Assist=0, MasuCntMenu=0, MasuCnt=6)
        for move in "31 43 54 53 44 45 24 55".split():
            self.play(int(move[0]), int(move[1]))
        self.assertTrue(self.page.get_by_text("プレイヤー1はパスです。", exact=True).count())
        self.assertEqual(self.mark_count(), 0)

    def test_assist_can_be_changed_during_a_game_and_survives_reload(self):
        self.open_game(Mode=1, Assist=1, MasuCntMenu=0, MasuCnt=6)
        self.play(3, 1)
        self.play(4, 3)
        before = self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])")
        moves = self.page.locator(".moves li").all_inner_texts()
        self.assertGreater(self.mark_count(), 0)
        self.page.locator(".setting").click()
        self.page.locator('#mAssist label:has(input[value="0"])').click()
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            self.page.locator("#appMenuModal .apply").click()
        self.idle()
        self.assertFalse(self.page.locator("#appMenuModal .start").is_visible())
        self.assertEqual(self.mark_count(), 0)
        self.assertEqual(self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])"), before)
        self.assertEqual(self.page.locator(".moves li").all_inner_texts(), moves)
        self.page.reload()
        self.idle()
        self.assertEqual(self.mark_count(), 0)
        self.assertEqual(self.page.locator(".moves li").all_inner_texts(), moves)
        self.assertEqual(self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])"), before)

    def test_strong_cpu_second_player_can_play(self):
        self.open_game(Type=2, Player=2, MasuCntMenu=0, MasuCnt=6)
        self.assertEqual(self.page.locator(".stone_black, .stone_white").count(), 5)
        self.assertGreater(self.mark_count(), 0)
        for _ in range(3):
            self.play_hint()

    def test_fair_cpu_option_starts_and_responds(self):
        self.open_game(Type=0, Player=2, MasuCntMenu=0, MasuCnt=6)
        self.page.locator(".setting").click()
        option = self.page.locator('#mType label:has(input[value="3"])')
        option.wait_for(state="visible")
        option.click()
        self.page.locator("#appMenuModal .apply").click()
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            self.page.locator("#appMenuModal .start").click()
        self.idle()
        self.assertEqual(self.page.locator(".stone_black, .stone_white").count(), 5)
        self.assertGreater(self.mark_count(), 0)
        for _ in range(2):
            self.play_hint()

    def test_lost_session_recovers(self):
        self.open_game(Mode=1, MasuCntMenu=0, MasuCnt=6)
        self.play(1, 3)
        before = self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])")
        self.server.restart()
        self.play_hint()
        after_move = self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])")
        self.assertNotEqual(after_move, before)
        self.page.reload()
        self.idle()
        self.assertEqual(self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])"), after_move)

        self.page.context.clear_cookies(name="reversi-game")
        self.page.context.clear_cookies(name="sessionid")
        self.expected_statuses.add(409)
        self.play_hint()
        self.assertIn(409, self.posts)
        self.page.get_by_text("対局が切れました").wait_for(timeout=10000)
        self.idle()
        self.play_hint()

    def test_board_size_persists(self):
        self.open_game()
        self.page.locator(".setting").click()
        self.page.locator('#mMasuCntMenu label:has(input[value="2"])').click()
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController"), timeout=20000):
            self.page.locator("#appMenuModal .apply").click()
        self.idle()
        self.assertEqual(self.page.locator(".square-wrapper").count(), 100)
        self.page.reload()
        self.idle()
        self.assertEqual(self.page.locator(".square-wrapper").count(), 100)

    def test_first_visit_without_saved_settings_can_play(self):
        # Every other test saves settings first. A new player has none.
        self.page.goto(self.server.url, wait_until="domcontentloaded")
        self.idle()
        self.assertEqual(self.page.locator(".stone_black, .stone_white").count(), 4)
        self.play_hint()
        self.assertGreater(self.page.locator(".stone_black, .stone_white").count(), 4)

    def test_reload_resumes_board_and_move_list(self):
        self.open_game(Mode=1, MasuCntMenu=0, MasuCnt=6)
        self.play(1, 3)
        before = self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])")
        moves = self.page.locator(".moves li").all_inner_texts()
        turn = self.page.locator(".cur_col_msg").inner_text()
        self.page.reload()
        self.idle()
        after = self.page.locator(".square-wrapper").evaluate_all(
            "els => els.map(e => [e.dataset.y, e.dataset.x, e.querySelector('.stone_black') ? 'black' : e.querySelector('.stone_white') ? 'white' : ''])")
        self.assertEqual(after, before)
        self.assertEqual(self.page.locator(".moves li").all_inner_texts(), moves)
        self.assertEqual(self.page.locator(".cur_col_msg").inner_text(), turn)


    def test_failed_move_response_recovers_with_redraw(self):
        self.open_game(Mode=1, MasuCntMenu=0, MasuCnt=6)
        self.drop_next_move = True
        target = self.page.locator('.square-wrapper[data-y="1"][data-x="3"]')
        target.click()
        self.page.get_by_text("通信エラー", exact=False).wait_for(timeout=10000)
        self.assertFalse(self.drop_next_move)
        target.click()
        self.idle()
        self.assertTrue(self.page.locator('.square-wrapper[data-y="1"][data-x="3"] .stone_black').count())
        self.assertNotIn("ゲーム終了", self.page.locator(".game_msg.result").inner_text() if self.page.locator(".game_msg.result").count() else "")

    def test_last_move_marker_is_drawn(self):
        self.open_game(Mode=1, MasuCntMenu=0, MasuCnt=6)
        self.play(1, 3)
        markers = self.page.locator(".last_move")
        self.assertEqual(markers.count(), 1)
        self.assertEqual(markers.first.evaluate("e => [e.closest('.square-wrapper').dataset.y, e.closest('.square-wrapper').dataset.x]"), ["1", "3"])

    def test_undo_takes_back_one_two_player_move(self):
        self.open_game(Mode=1, MasuCntMenu=0, MasuCnt=6)
        self.play(1, 3)
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/FrontController")):
            self.page.locator(".undo").click()
        self.idle()
        self.assertEqual(self.page.locator(".stone_black, .stone_white").count(), 4)
        self.assertTrue(self.page.locator(".undo").is_disabled())

    def test_record_lists_moves_and_counts_cpu_result(self):
        self.open_game(MasuCntMenu=0, MasuCnt=6)
        self.finish_game()
        self.page.locator(".record").click()
        self.page.locator("#recordModal").wait_for(state="visible")
        self.assertGreater(self.page.locator("#recordModal .moves li").count(), 0)
        record = self.page.locator("#mRecord ul").inner_text()
        counts = re.search(r"(\d+)勝 (\d+)敗 (\d+)分", record)
        self.assertIsNotNone(counts)
        self.assertEqual(sum(map(int, counts.groups())), 1)


if __name__ == "__main__":
    unittest.main()
