"""Build the callback JSON returned to the Reversi page."""


class JsonPresenter:
    """Collect model delegate calls as ordered page callback dictionaries."""

    def __init__(self):
        """Initialize an empty callback sequence."""
        ## The commands for the page, by their order.
        self.__funcs = {}

    def __add(self, name, *values):
        """Append a command with its supplied values in parameter order."""
        command = {'func': name}
        command.update({f'param{index}': value for index, value in enumerate(values, 1)})
        self.__funcs[len(self.__funcs)] = command

    def ViewMsgDlg(self, title, msg):
        """Append a message dialog command."""
        self.__add('ViewMsgDlg', title, msg)

    def DrawSingle(self, y, x, sts, bk, text):
        """Append a board square drawing command."""
        self.__add('DrawSingle', y, x, sts, bk, text)

    def CurColMsg(self, text):
        """Append the current color message command."""
        self.__add('CurColMsg', text)

    def CurStsMsg(self, text):
        """Append the current status message command."""
        self.__add('CurStsMsg', text)

    def Wait(self, time):
        """Append a wait command with milliseconds."""
        self.__add('Wait', time)

    def LastMove(self, y, x):
        """Append the last move coordinates command."""
        self.__add('LastMove', y, x)

    def Moves(self, text, canUndo):
        """Append the move history and its legacy undo marker."""
        self.__add('Moves', text, '1' if canUndo else '')

    def GameResult(self, winner, player, level):
        """Append a game result command."""
        self.__add('GameResult', winner, player, level)

    def response(self):
        """Return the success reply and ordered callback map."""
        return {'auth': '[SUCCESS]', 'callbacks': {'funcs': self.__funcs}}
