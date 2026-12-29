"""Compact, replayable representation of an unfinished game cookie."""

import re

from .model import ReversiPlay, ReversiSetting

COOKIE_NAME = 'reversi-game'
COOKIE_PATH = '/FrontController'
MAX_COOKIE_LENGTH = 64 + 2 * 20 * 20
_FIELDS = 10
_BASE36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def encode_game(play):
    setting = play.mSetting
    flag = int(play.undone)
    moves = ''.join(_BASE36[y] + _BASE36[x] for y, x in play.moves())
    fields = (2, setting.mMode, setting.mType, setting.mPlayer, setting.mAssist,
              setting.mGameSpd, setting.mEndAnim, setting.mMasuCnt, flag)
    return '.'.join(str(value) for value in fields) + '.' + moves


def decode_game(value):
    if not isinstance(value, str) or len(value) > MAX_COOKIE_LENGTH:
        raise ValueError('invalid game cookie length')
    fields = value.split('.')
    if len(fields) != _FIELDS or fields[0] != '2':
        raise ValueError('invalid game cookie format')
    if any(not re.fullmatch(r'[0-9]+', field, flags=re.ASCII) for field in fields[1:9]):
        raise ValueError('invalid game cookie settings')
    if fields[8] not in ('0', '1'):
        raise ValueError('invalid game cookie undo flag')
    state = fields[9]
    if not re.fullmatch(r'(?:[0-9a-z][0-9a-z])*', state, flags=re.ASCII):
        raise ValueError('invalid game cookie moves')
    values = [int(field) for field in fields[1:9]]
    mode, strength, player, assist, speed, end_anim, size, undone = values
    setting = ReversiSetting.ReversiSetting()
    setting.mMode, setting.mType, setting.mPlayer = mode, strength, player
    setting.mAssist, setting.mGameSpd, setting.mEndAnim = assist, speed, end_anim
    setting.mMasuCnt = size
    moves = [(int(state[i], 36), int(state[i + 1], 36)) for i in range(0, len(state), 2)]
    play = ReversiPlay.ReversiPlay.replayReversiPlay(setting, moves, bool(undone))
    play.setSpeedIntervals()
    return play
