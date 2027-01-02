"""Tests for game operation coordination."""

import unittest
from unittest.mock import Mock

from .usecase.interactor import Interactor
from .model import ReversiSetting


class InteractorTests(unittest.TestCase):
    """Check each operation and delegate lifecycle."""

    def setUp(self):
        """Create a mock play and presenter."""
        self.game = Mock()
        self.presenter = Mock()
        self.interactor = Interactor(self.game, self.presenter)

    def record(self, method):
        """Make a method of the mock note the delegate and the setting that it sees."""
        seen = []
        getattr(self.game, method).side_effect = lambda *args: seen.append((self.game.mDelegate, self.game.mSetting))
        return seen

    def test_reset_redraw_undo_and_play(self):
        """Dispatch the four direct operations with the presenter connected only meanwhile."""
        for method, args in (("reset", ()), ("redraw", ()), ("undo", ()), ("play", (2, 4))):
            with self.subTest(method=method):
                seen = self.record(method)
                getattr(self.interactor, method)(*args)
                getattr(self.game, method).assert_called_once_with(*args)
                self.assertEqual([delegate for delegate, _ in seen], [self.presenter])
                self.assertIsNone(self.game.mDelegate)
                getattr(self.game, method).reset_mock()

    def test_set_setting_uses_loaded_game_and_resets(self):
        """Apply settings to the existing game before resetting it."""
        setting = object()
        seen = self.record('reset')
        self.interactor.set_setting(setting)
        self.assertIs(self.interactor.game, self.game)
        self.assertEqual(seen, [(self.presenter, setting)])
        self.assertIsNone(self.game.mDelegate)

    def test_set_setting_creates_missing_game(self):
        """Create and configure a game when play is None."""
        interactor = Interactor(None, self.presenter)
        interactor.set_setting(ReversiSetting.ReversiSetting())
        self.assertIsNotNone(interactor.game)
        self.assertIsNone(interactor.game.mDelegate)

    def test_resume_compatible_game_sets_speed_and_redraws(self):
        """Resume a compatible game in setting, speed, redraw order."""
        setting = ReversiSetting.ReversiSetting()
        self.game.canContinue.return_value = True
        calls = []
        self.game.setSpeedIntervals.side_effect = lambda: calls.append('speed')
        self.game.redraw.side_effect = lambda: calls.append('redraw')
        self.interactor.resume(setting)
        self.assertIs(self.game.mSetting, setting)
        self.assertEqual(calls, ['speed', 'redraw'])
        self.assertIsNone(self.game.mDelegate)

    def test_resume_incompatible_and_missing_game_set_up_new_game(self):
        """Use set_setting for incompatible play and avoid probing None."""
        setting = ReversiSetting.ReversiSetting()
        self.game.canContinue.return_value = False
        self.interactor.resume(setting)
        self.game.reset.assert_called_once_with()
        self.assertIs(self.game.mSetting, setting)
        self.game.canContinue.reset_mock()
        missing = Interactor(None, self.presenter)
        missing.resume(setting)
        self.game.canContinue.assert_not_called()
        self.assertIsNotNone(missing.game)

    def test_delegate_is_cleared_when_operation_raises(self):
        """Clear the temporary delegate even if game code raises."""
        self.game.redraw.side_effect = RuntimeError('broken')
        with self.assertRaises(RuntimeError):
            self.interactor.redraw()
        self.assertIsNone(self.game.mDelegate)


if __name__ == '__main__':
    unittest.main()
