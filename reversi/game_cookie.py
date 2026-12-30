"""Compact, replayable representation of an unfinished game cookie."""

import re

from .model import ReversiPlay, ReversiSetting

## 対局を保存する cookie の名前。
COOKIE_NAME = 'reversi-game'
## cookie を送るパス。
COOKIE_PATH = '/FrontController'
## cookie の期限の秒数。30 日。
COOKIE_MAX_AGE = 30 * 24 * 60 * 60
## cookie の最大の長さ。設定に 64 文字、着手に 20x20 マス分の 2 文字ずつ。
MAX_COOKIE_LENGTH = 64 + 2 * 20 * 20
## ピリオドで区切った項目の数。
_FIELDS = 10
## 座標 1 つを 1 文字で表す 36 進数の文字。
_BASE36 = '0123456789abcdefghijklmnopqrstuvwxyz'


############################################################################
#	@brief			対局を cookie に入れる文字列にする
#	@fn			encode_game(play)
#	@param[in]		play	進行中の対局
#	@return			形式の版、設定、待ったの有無、着手をピリオドでつないだ文字列
#
############################################################################
def encode_game(play):
    setting = play.mSetting
    flag = int(play.undone)
    moves = ''.join(_BASE36[y] + _BASE36[x] for y, x in play.moves())
    fields = (2, setting.mMode, setting.mType, setting.mPlayer, setting.mAssist,
              setting.mGameSpd, setting.mEndAnim, setting.mMasuCnt, flag)
    return '.'.join(str(value) for value in fields) + '.' + moves


############################################################################
#	@brief			cookie の文字列を検査し、着手をやり直して対局を復元する。不正なら ValueError
#	@fn			decode_game(value)
#	@param[in]		value	cookie の値
#	@return			復元した対局
#
############################################################################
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
