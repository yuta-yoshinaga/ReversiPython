"""Compact JSON encoding for a resumable game session."""

from .model import ReversiPlay


_RANGES = {
    'mMode': (0, 1), 'mType': (0, 3), 'mPlayer': (1, 2), 'mAssist': (0, 1),
    'mGameSpd': (0, 2), 'mEndAnim': (0, 1), 'mMasuCntMenu': None, 'mMasuCnt': (6, 20),
    'mPlayCpuInterVal': (0, 60000), 'mPlayDrawInterVal': (0, 60000),
    'mEndDrawInterVal': (0, 60000), 'mEndInterVal': (0, 60000),
}
_COLORS = ('mPlayerColor1', 'mPlayerColor2', 'mBackGroundColor', 'mBorderColor')


def dump_play(play):
    if type(play) is not ReversiPlay.ReversiPlay:
        raise ValueError('expected ReversiPlay')
    state = play.sessionState()
    state['setting'] = {name: getattr(play.mSetting, name) for name in (*_RANGES, *_COLORS)}
    if state['board']['old'] == state['board']['board']:
        state['board']['old'] = None
    _check(state)
    return {'version': 2, 'play': state}


def load_play(data):
    if (not _has_keys(data, 'version', 'play') or
            type(data['version']) is not int or data['version'] != 2):
        raise ValueError('unsupported session state')
    _check(data['play'])
    return ReversiPlay.ReversiPlay.fromSessionState(data['play'])


def _check(state):
    """Raise ValueError unless state is one that fromSessionState can restore."""
    if not _has_keys(state, 'setting', 'board', 'turn', 'end', 'lock', 'undone'):
        raise ValueError('invalid session state fields')
    setting = state['setting']
    if (not _has_keys(setting, *_RANGES, *_COLORS) or
            not all(_is_int(setting[name], limits) for name, limits in _RANGES.items()) or
            not all(type(setting[name]) is str for name in _COLORS)):
        raise ValueError('invalid session setting')
    if (not _is_int(state['turn'], (0, 2)) or not _is_int(state['end'], (0, 1)) or
            not _is_int(state['lock'], (0, 1)) or type(state['undone']) is not bool):
        raise ValueError('invalid session flags')

    size = setting['mMasuCnt']
    board = state['board']
    if (not _has_keys(board, 'board', 'old', 'moves') or not _is_board(board['board'], size) or
            board['old'] is not None and not _is_board(board['old'], size)):
        raise ValueError('invalid session board')
    moves = board['moves']
    if type(moves) is not list or len(moves) > size * size or not all(
            type(move) is list and len(move) == 3 and _is_int(move[0], (1, 2)) and
            _is_int(move[1], (0, size - 1)) and _is_int(move[2], (0, size - 1)) for move in moves):
        raise ValueError('invalid session moves')


def _has_keys(value, *keys):
    return type(value) is dict and set(value) == set(keys)


def _is_int(value, limits):
    return type(value) is int and (limits is None or limits[0] <= value <= limits[1])


def _is_board(value, size):
    return type(value) is str and len(value) == size * size and set(value) <= set('012')
