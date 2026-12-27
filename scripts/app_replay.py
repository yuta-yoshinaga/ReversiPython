#!/usr/bin/env python3
"""Play a fixed two-player game over HTTP and compare every response with a recording.

Usage: app_replay.py BASE_URL RECORDING [--record]
Two-player games use no randomness, so the responses must be identical whatever
framework version or session storage is behind them.
"""
import hashlib
import http.cookiejar
import json
import sys
import urllib.parse
import urllib.request

SETTING = {
    'mMode': 1, 'mType': 2, 'mPlayer': 1, 'mAssist': 1, 'mGameSpd': 1, 'mEndAnim': 1,
    'mMasuCntMenu': 1, 'mMasuCnt': 8, 'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
    'mEndDrawInterVal': 0, 'mEndInterVal': 0, 'mPlayerColor1': '#000000',
    'mPlayerColor2': '#FFFFFF', 'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000',
}
# A whole game, with three refused moves among the legal ones.
MOVES = [
    (0, 0), (2, 4), (2, 3), (0, 0), (1, 2), (1, 3), (0, 2), (0, 1), (0, 0), (0, 3),
    (0, 4), (1, 5), (1, 4), (0, 5), (0, 6), (1, 6), (2, 1), (1, 1), (2, 0), (1, 0),
    (2, 2), (2, 5), (1, 7), (0, 7), (2, 6), (2, 7), (3, 5), (3, 0), (4, 0), (4, 5),
    (5, 2), (4, 1), (4, 2), (3, 2), (4, 1), (4, 6), (5, 3), (3, 6), (3, 1), (5, 1),
    (3, 7), (4, 7), (5, 0), (5, 4), (5, 5), (5, 6), (5, 7), (6, 0), (6, 1), (6, 2),
    (6, 3), (6, 4), (6, 5), (6, 6), (7, 0), (7, 1), (7, 2), (7, 3), (7, 4), (6, 7),
    (7, 5), (7, 6), (7, 7),
]


class Client:
    def __init__(self, base):
        self.url = base.rstrip('/') + '/'
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.opener.open(self.url, timeout=10).read()
        self.token = next(c.value for c in self.jar if c.name == 'csrftoken')

    def post(self, **fields):
        request = urllib.request.Request(self.url + 'FrontController',
                                         data=urllib.parse.urlencode(fields).encode(),
                                         headers={'X-CSRFToken': self.token})
        return json.loads(self.opener.open(request, timeout=10).read().decode('utf-8'))


def calls(response):
    items = response['callbacks']['funcs'].items()
    return [call for _, call in sorted(items, key=lambda item: int(item[0]))]


def digest(response):
    text = json.dumps([response['auth'], calls(response)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def play(client):
    steps = [['setSetting', digest(client.post(func='setSetting', para=json.dumps(SETTING)))],
             ['reset', digest(client.post(func='reset'))]]
    for y, x in MOVES:
        response = client.post(func='reversiPlay', y=y, x=x)
        messages = [c['param1'] + c['param2'] for c in calls(response) if c['func'] == 'ViewMsgDlg']
        steps.append(['play {},{} {}'.format(y, x, ' '.join(messages)).rstrip(), digest(response)])
    return steps


def main():
    base, path = sys.argv[1:3]
    steps = play(Client(base))
    if '--record' in sys.argv[3:]:
        with open(path, 'w', encoding='utf-8') as recording:
            json.dump(steps, recording, ensure_ascii=False, indent=0)
            recording.write('\n')
        print('recorded {} responses'.format(len(steps)))
        return 0
    with open(path, encoding='utf-8') as recording:
        expected = json.load(recording)
    for number, (got, want) in enumerate(zip(steps, expected)):
        if got != want:
            print('response {} differs: got {}, recorded {}'.format(number, got, want), file=sys.stderr)
            return 1
    if len(steps) != len(expected):
        print('got {} responses, recorded {}'.format(len(steps), len(expected)), file=sys.stderr)
        return 1
    print('replayed {} responses, all identical'.format(len(steps)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
