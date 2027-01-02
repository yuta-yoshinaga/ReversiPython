"""Coordinate Reversi play operations and delegate callback collection."""

from ..model import ReversiPlay


class Interactor:
    """Run a game operation while its presenter is connected as delegate."""

    def __init__(self, play, presenter):
        """Store the optional current play and callback presenter."""
        ## The current game, or None.
        self.__game = play
        ## The receiver of the callbacks.
        self.__presenter = presenter

    @property
    def game(self):
        """Return the current game, or None when none has been loaded."""
        return self.__game

    def __operate(self, operation):
        """Connect the presenter for one operation and always disconnect it."""
        self.__game.mDelegate = self.__presenter
        try:
            return operation()
        finally:
            self.__game.mDelegate = None

    def set_setting(self, setting):
        """Apply settings and reset the loaded game, creating one if needed."""
        if self.__game is None:
            self.__game = ReversiPlay.ReversiPlay()

        def set_and_reset():
            self.__game.mSetting = setting
            self.__game.reset()

        self.__operate(set_and_reset)

    def resume(self, setting):
        """Resume compatible play or apply settings and start a new game."""
        if self.__game is not None and self.__game.canContinue(setting):
            def resume_game():
                self.__game.mSetting = setting
                self.__game.setSpeedIntervals()
                self.__game.redraw()
            self.__operate(resume_game)
        else:
            self.set_setting(setting)

    def reset(self):
        """Reset the current game."""
        self.__operate(self.__game.reset)

    def redraw(self):
        """Ask the current game to redraw itself."""
        self.__operate(self.__game.redraw)

    def undo(self):
        """Undo the latest eligible move."""
        self.__operate(self.__game.undo)

    def play(self, y, x):
        """Play one move through ReversiPlay.play."""
        self.__operate(lambda: self.__game.play(y, x))
