import json
import re

from .model import ReversiConst, ReversiSetting


def parse_int(value):
    """Return an integer given as a number or as its digits. Raise ValueError for anything else."""
    if type(value) is int or isinstance(value, str) and re.fullmatch(r'[+-]?[0-9]+', value):
        return int(value)
    raise ValueError('invalid integer')


def parse_setting(text):
    """Return the ReversiSetting in a JSON text. Missing fields take their defaults."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError('invalid setting JSON') from exc
    if not isinstance(data, dict):
        raise ValueError('setting must be an object')

    setting = ReversiSetting.ReversiSetting()
    ranges = {
        'mMode': (ReversiConst.ReversiConst.DEF_MODE_ONE, ReversiConst.ReversiConst.DEF_MODE_TWO),
        'mType': (ReversiConst.ReversiConst.DEF_TYPE_EASY, ReversiConst.ReversiConst.DEF_TYPE_HARD),
        'mPlayer': (ReversiConst.ReversiConst.REVERSI_STS_BLACK, ReversiConst.ReversiConst.REVERSI_STS_WHITE),
        'mAssist': (ReversiConst.ReversiConst.DEF_ASSIST_OFF, ReversiConst.ReversiConst.DEF_ASSIST_ON),
        'mGameSpd': (ReversiConst.ReversiConst.DEF_GAME_SPD_FAST, ReversiConst.ReversiConst.DEF_GAME_SPD_SLOW),
        'mEndAnim': (ReversiConst.ReversiConst.DEF_END_ANIM_OFF, ReversiConst.ReversiConst.DEF_END_ANIM_ON),
        'mMasuCnt': (ReversiConst.ReversiConst.DEF_MASU_CNT_6_VAL,
                     ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL),
    }
    numeric = set(ranges) | {'mMasuCntMenu', 'mPlayCpuInterVal', 'mPlayDrawInterVal',
                             'mEndDrawInterVal', 'mEndInterVal'}
    colors = {'mPlayerColor1', 'mPlayerColor2', 'mBackGroundColor', 'mBorderColor'}
    for name in numeric | colors:
        if name not in data:
            continue
        value = data[name]
        if name in colors:
            if not isinstance(value, str):
                raise ValueError('invalid color')
            try:
                if len(value.encode('utf-8')) > 64:
                    raise ValueError('invalid color')
            except UnicodeEncodeError as exc:
                raise ValueError('invalid color') from exc
            setattr(setting, name, value)
            continue
        value = parse_int(value)
        if name in ranges and not ranges[name][0] <= value <= ranges[name][1]:
            raise ValueError('integer out of range')
        if name in {'mPlayCpuInterVal', 'mPlayDrawInterVal', 'mEndDrawInterVal', 'mEndInterVal'} and not 0 <= value <= 60000:
            raise ValueError('time out of range')
        setattr(setting, name, value)
    return setting
