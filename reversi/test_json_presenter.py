"""Tests for JSON callback presentation."""

import json
import unittest

from .adapter.json_presenter import JsonPresenter


class JsonPresenterTests(unittest.TestCase):
    """Verify callback names, order, and values."""

    def test_eight_callback_json_strings(self):
        """Keep each callback's exact compact JSON representation."""
        cases = [
            ('ViewMsgDlg', ('title', 'message'), '{"func":"ViewMsgDlg","param1":"title","param2":"message"}'),
            ('DrawSingle', (1, 2, 3, 4, 'x'), '{"func":"DrawSingle","param1":1,"param2":2,"param3":3,"param4":4,"param5":"x"}'),
            ('CurColMsg', ('black',), '{"func":"CurColMsg","param1":"black"}'),
            ('CurStsMsg', ('playing',), '{"func":"CurStsMsg","param1":"playing"}'),
            ('Wait', (12,), '{"func":"Wait","param1":12}'),
            ('LastMove', (2, 3), '{"func":"LastMove","param1":2,"param2":3}'),
            ('Moves', ('1d2', True), '{"func":"Moves","param1":"1d2","param2":"1"}'),
            ('GameResult', (1, 2, 3), '{"func":"GameResult","param1":1,"param2":2,"param3":3}'),
        ]
        for name, args, expected in cases:
            with self.subTest(name=name):
                presenter = JsonPresenter()
                getattr(presenter, name)(*args)
                self.assertEqual(json.dumps(presenter.response()['callbacks']['funcs'][0], separators=(',', ':')), expected)
        presenter = JsonPresenter()
        presenter.Moves('', False)
        self.assertEqual(presenter.response()['callbacks']['funcs'][0]['param2'], '')

    def test_commands_keep_their_order(self):
        """Number the commands from zero in the order of the calls."""
        presenter = JsonPresenter()
        presenter.Wait(2)
        presenter.CurColMsg('black')
        self.assertEqual(presenter.response()['callbacks']['funcs'], {
            0: {'func': 'Wait', 'param1': 2}, 1: {'func': 'CurColMsg', 'param1': 'black'}})

    def test_empty_response(self):
        """Return the success envelope with empty funcs when no commands exist."""
        self.assertEqual(JsonPresenter().response(), {'auth': '[SUCCESS]', 'callbacks': {'funcs': {}}})


if __name__ == '__main__':
    unittest.main()
