#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="${PYTHON:-python}"
export SECRET_KEY="${SECRET_KEY:-smoke-only-secret-key}"
port="${PORT:-18080}"
tmp_dir="$(mktemp -d)"
server_pid=""

cleanup() {
    if [[ -n "$server_pid" ]]; then
        kill "$server_pid" 2>/dev/null || true
        wait "$server_pid" 2>/dev/null || true
    fi
    rm -rf "$tmp_dir"
}
trap cleanup EXIT

fail() {
    printf 'App smoke check failed: %s\n' "$1" >&2
    if [[ -f "$tmp_dir/server.log" ]]; then
        printf '%s\n' '--- server log (last 40 lines) ---' >&2
        tail -n 40 "$tmp_dir/server.log" >&2 || true
    fi
    exit 1
}

while IFS= read -r -d '' tracked_file; do
    [[ "$tracked_file" == docs/* ]] && continue
    [[ -f "$repo_root/$tracked_file" ]] || continue
    mkdir -p "$tmp_dir/$(dirname "$tracked_file")"
    cp "$repo_root/$tracked_file" "$tmp_dir/$tracked_file"
done < <(git -C "$repo_root" ls-files -z --cached --others --exclude-standard)

cd "$tmp_dir"
"$python_bin" manage.py makemigrations --check --dry-run || fail 'makemigrations check failed'
"$python_bin" manage.py collectstatic --noinput >collectstatic.log 2>&1 || fail 'collectstatic failed'
"$python_bin" manage.py migrate >migrate.log 2>&1 || fail 'migrate failed'
DJANGO_SETTINGS_MODULE=reversiPython.settings "$python_bin" -m gunicorn.app.wsgiapp wsgi -b "127.0.0.1:$port" >server.log 2>&1 &
server_pid=$!

ready=0
for ((attempt = 0; attempt < 20; attempt++)); do
    if "$python_bin" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:$port/', timeout=1)" >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 1
done
[[ "$ready" -eq 1 ]] || fail 'server did not accept connections within 20 seconds'

SMOKE_PORT="$port" "$python_bin" - <<'PY' || fail 'HTTP, static asset, CSRF, or game response validation failed'
import http.cookiejar
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

base = 'http://127.0.0.1:' + os.environ['SMOKE_PORT']

class StaticReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.manifest_url = None
        self.og_image = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'manifest':
            self.manifest_url = attrs.get('href')
        if tag == 'meta' and attrs.get('property') == 'og:image':
            self.og_image = attrs.get('content')
        for key in ('src', 'href'):
            value = attrs.get(key, '')
            if '/static/' in value:
                self.urls.append(urllib.parse.urljoin(base + '/', value))

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
try:
    with opener.open(base + '/', timeout=5) as response:
        if response.status != 200:
            raise RuntimeError('GET / returned {}'.format(response.status))
        html = response.read().decode('utf-8', 'replace')
    parser = StaticReferences()
    parser.feed(html)
    if not parser.urls:
        raise RuntimeError('page contains no /static/ src or href')
    if not parser.manifest_url:
        raise RuntimeError('page contains no manifest link')
    if not parser.og_image:
        raise RuntimeError('page contains no og:image')
    for url in parser.urls:
        with opener.open(url, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError('{} returned {}'.format(url, response.status))
            content_type = response.headers.get('Content-Type', '').lower()
            if content_type.startswith('text/html'):
                raise RuntimeError('{} returned HTML instead of a static asset'.format(url))
    manifest_url = urllib.parse.urljoin(base + '/', parser.manifest_url)
    with opener.open(manifest_url, timeout=5) as response:
        manifest = json.loads(response.read().decode('utf-8'))
    start_url = urllib.parse.urljoin(manifest_url, manifest.get('start_url', ''))
    with opener.open(start_url, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError('{} returned {}'.format(start_url, response.status))
    icons = manifest.get('icons')
    if not icons:
        raise RuntimeError('manifest contains no icons')
    for icon in icons:
        icon_url = urllib.parse.urljoin(manifest_url, icon.get('src', ''))
        with opener.open(icon_url, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError('{} returned {}'.format(icon_url, response.status))
            if not response.headers.get('Content-Type', '').lower().startswith('image/png'):
                raise RuntimeError('{} did not return image/png'.format(icon_url))
    og_image = urllib.parse.urlparse(parser.og_image)
    if og_image.scheme != 'https' or not og_image.netloc:
        raise RuntimeError('og:image is not an absolute HTTPS URL')
    og_image_url = urllib.parse.urljoin(base + '/', og_image.path)
    with opener.open(og_image_url, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError('{} returned {}'.format(og_image_url, response.status))
        if not response.headers.get('Content-Type', '').lower().startswith('image/png'):
            raise RuntimeError('{} did not return image/png'.format(og_image_url))
    for path in ('/static/reversi/css/theme/Cerulean/bootstrap.min.css',
                 '/static/reversi/css/theme/fonts/glyphicons-halflings-regular.woff2'):
        url = base + path
        with opener.open(url, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError('{} returned {}'.format(url, response.status))
            content_type = response.headers.get('Content-Type', '').lower()
            if content_type.startswith('text/html'):
                raise RuntimeError('{} returned HTML instead of a static asset'.format(url))
    csrf = next((cookie.value for cookie in jar if cookie.name == 'csrftoken'), None)
    if not csrf:
        raise RuntimeError('GET / did not set a csrftoken cookie')

    def post(fields):
        request = urllib.request.Request(base + '/FrontController',
                                         data=urllib.parse.urlencode(fields).encode(),
                                         headers={'X-CSRFToken': csrf, 'Origin': base})
        with opener.open(request, timeout=5) as response:
            payload = json.loads(response.read().decode('utf-8'))
        if payload.get('auth') != '[SUCCESS]':
            raise RuntimeError('{} was not accepted: {!r}'.format(fields, payload))
        return list(payload['callbacks']['funcs'].values())

    setting = {
        'mMode': 1, 'mType': 2, 'mPlayer': 1, 'mAssist': 1,
        'mGameSpd': 1, 'mEndAnim': 1, 'mMasuCntMenu': 1, 'mMasuCnt': 8,
        'mPlayCpuInterVal': 0, 'mPlayDrawInterVal': 0,
        'mEndDrawInterVal': 0, 'mEndInterVal': 0,
        'mPlayerColor1': '#000000', 'mPlayerColor2': '#FFFFFF',
        'mBackGroundColor': '#00FF00', 'mBorderColor': '#000000',
    }
    post({'func': 'setSetting', 'para': json.dumps(setting)})

    def reset_status(origin):
        request = urllib.request.Request(base + '/FrontController',
                                         data=urllib.parse.urlencode({'func': 'reset'}).encode(),
                                         headers={'X-CSRFToken': csrf, 'Origin': origin})
        try:
            with opener.open(request, timeout=5) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code

    if reset_status(base) != 200:
        raise RuntimeError('same-host Origin POST was not accepted')
    if reset_status('http://different.example') != 403:
        raise RuntimeError('different-host Origin POST was not rejected with 403')

    funcs = post({'func': 'reversiPlay', 'y': '2', 'x': '4'})
    # Black (1) must be drawn on the square that was played.
    if not any(item.get('func') == 'DrawSingle'
               and (item['param1'], item['param2'], item['param3']) == (2, 4, 1) for item in funcs):
        raise RuntimeError('the move at (2, 4) was not drawn: {!r}'.format(funcs[:5]))
except Exception as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(1)
print('App smoke check passed: home, {} static assets, theme assets, and reversiPlay'.format(len(parser.urls) + 2))
PY
"$python_bin" scripts/app_replay.py "http://127.0.0.1:$port" scripts/fixtures/two-player-game.json || fail 'recorded two-player game responses differ'
