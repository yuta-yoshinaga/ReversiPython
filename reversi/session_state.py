"""JSON encoding for the small, explicit set of session game classes."""

from .model import Reversi, ReversiAnz, ReversiHistory, ReversiPlay, ReversiPoint, ReversiSetting


_CLASSES = {
    cls.__name__: cls for cls in (
        ReversiPlay.ReversiPlay, Reversi.Reversi,
        ReversiSetting.ReversiSetting, ReversiPoint.ReversiPoint,
        ReversiHistory.ReversiHistory, ReversiAnz.ReversiAnz,
    )
}
_DELEGATE = '_ReversiPlay__mDelegate'


def _sample(cls):
    if cls is Reversi.Reversi:
        return cls(20, 20)
    return cls()


_FIELDS = {
    name: tuple(field for field in vars(_sample(cls))
                if name != 'ReversiPlay' or field != _DELEGATE)
    for name, cls in _CLASSES.items()
}
_PROTOTYPES = {name: vars(_sample(cls)) for name, cls in _CLASSES.items()}


def _encode(value):
    if type(value) in (str, int, float, bool):
        return value
    if isinstance(value, list):
        return [_encode(item) for item in value]
    cls_name = type(value).__name__
    if cls_name not in _CLASSES or type(value) is not _CLASSES[cls_name]:
        raise ValueError('unsupported session value type')
    values = vars(value)
    fields = _FIELDS[cls_name]
    extras = set(values) - set(fields)
    if cls_name == 'ReversiPlay':
        extras.discard(_DELEGATE)
    if extras or any(field not in values for field in fields):
        raise ValueError('unexpected session object fields')
    if any(not _matches(values[field], _PROTOTYPES[cls_name][field]) for field in fields):
        raise ValueError('invalid session field type or shape')
    return {cls_name: [_encode(values[field]) for field in fields]}


def dump_play(play):
    if type(play) is not _CLASSES['ReversiPlay']:
        raise ValueError('expected ReversiPlay')
    return {'version': 1, 'play': _encode(play)}


def _matches(value, prototype, encoded=False):
    if type(prototype) in (str, int, float, bool):
        return type(value) is type(prototype)
    if isinstance(prototype, list):
        return isinstance(value, list) and len(value) == len(prototype) and all(
            _matches(item, expected, encoded) for item, expected in zip(value, prototype))
    if type(prototype).__name__ in _CLASSES:
        if encoded:
            return isinstance(value, dict) and list(value) == [type(prototype).__name__]
        return type(value) is type(prototype)
    return False


def _decode(value):
    if type(value) in (str, int, float, bool):
        return value
    if isinstance(value, list):
        return [_decode(item) for item in value]
    if not isinstance(value, dict) or len(value) != 1:
        raise ValueError('invalid session object')
    name, items = next(iter(value.items()))
    if name not in _CLASSES or not isinstance(items, list):
        raise ValueError('unknown session object')
    fields = _FIELDS[name]
    if len(items) != len(fields):
        raise ValueError('invalid session object field count')
    instance = _CLASSES[name].__new__(_CLASSES[name])
    for field, item in zip(fields, items):
        if not _matches(item, _PROTOTYPES[name][field], encoded=True):
            raise ValueError('invalid session field type or shape')
        setattr(instance, field, _decode(item))
    if name == 'ReversiPlay':
        setattr(instance, _DELEGATE, None)
    return instance


def load_play(data):
    if (not isinstance(data, dict) or set(data) != {'version', 'play'}
            or type(data['version']) is not int or data['version'] != 1):
        raise ValueError('unsupported session state')
    play = _decode(data['play'])
    if type(play) is not _CLASSES['ReversiPlay']:
        raise ValueError('session state is not ReversiPlay')
    return play
