"""Compact JSON encoding for a resumable game session."""

from .model import ReversiPlay


## 設定の項目ごとの最小値と最大値。None は範囲を限らない整数。
_RANGES = {
    'mMode': (0, 1), 'mType': (0, 3), 'mPlayer': (1, 2), 'mAssist': (0, 1),
    'mGameSpd': (0, 2), 'mEndAnim': (0, 1), 'mMasuCntMenu': None, 'mMasuCnt': (6, 20),
    'mPlayCpuInterVal': (0, 60000), 'mPlayDrawInterVal': (0, 60000),
    'mEndDrawInterVal': (0, 60000), 'mEndInterVal': (0, 60000),
}
## 色を文字列で持つ設定の項目。
_COLORS = ('mPlayerColor1', 'mPlayerColor2', 'mBackGroundColor', 'mBorderColor')


############################################################################
#	@brief			対局を、JSON にできるセッションのデータにする。不正な状態なら ValueError
#	@fn			dump_play(play)
#	@param[in]		play	対局
#	@return			版と対局の状態を持つ辞書
#
############################################################################
def dump_play(play):
    if type(play) is not ReversiPlay.ReversiPlay:
        raise ValueError('expected ReversiPlay')
    state = play.sessionState()
    state['setting'] = {name: getattr(play.mSetting, name) for name in (*_RANGES, *_COLORS)}
    if state['board']['old'] == state['board']['board']:
        state['board']['old'] = None
    _check(state)
    return {'version': 2, 'play': state}


############################################################################
#	@brief			セッションのデータを検査して対局を復元する。不正なら ValueError
#	@fn			load_play(data)
#	@param[in]		data	dump_play が作ったデータ
#	@return			復元した対局
#
############################################################################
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


############################################################################
#	@brief			辞書のキーが、指定したものと過不足なく一致するかを返す
#	@fn			_has_keys(value, *keys)
#	@param[in]		value	調べる値
#	@param[in]		*keys	必要なキー
#	@return			一致すれば True
#
############################################################################
def _has_keys(value, *keys):
    return type(value) is dict and set(value) == set(keys)


############################################################################
#	@brief			範囲に収まる整数かを返す。bool は整数とみなさない
#	@fn			_is_int(value, limits)
#	@param[in]		value	調べる値
#	@param[in]		limits	最小値と最大値の組。None なら範囲を限らない
#	@return			収まる整数なら True
#
############################################################################
def _is_int(value, limits):
    return type(value) is int and (limits is None or limits[0] <= value <= limits[1])


############################################################################
#	@brief			盤面を表す文字列かを返す
#	@fn			_is_board(value, size)
#	@param[in]		value	調べる値
#	@param[in]		size	縦横のマス数
#	@return			0・1・2 だけの、マスの数と同じ長さの文字列なら True
#
############################################################################
def _is_board(value, size):
    return type(value) is str and len(value) == size * size and set(value) <= set('012')
