import os

from django.views.decorators.csrf import csrf_protect
from django.shortcuts import render
from django.http import Http404, HttpResponse
from django.http.response import JsonResponse
from django.conf import settings
from .model import ReversiPlay
from .session_state import dump_play, load_play
from .game_cookie import COOKIE_NAME, COOKIE_PATH, COOKIE_MAX_AGE, decode_game, encode_game
from .setting_input import parse_int, parse_setting
from . import FrontController


def version(request):
    commit = os.environ.get('RENDER_GIT_COMMIT') or 'unknown'
    return HttpResponse(
        commit + '\n',
        content_type='text/plain; charset=utf-8',
        headers={'Cache-Control': 'no-store'},
    )


def index_template(request):
    return render(request, 'reversi/index.html')


@csrf_protect
def frontController(request):
    if request.method != 'POST':
        raise Http404
    frc = FrontController.FrontController()
    resJson = {}
    rvPlay = None
    func = request.POST.get('func')
    if func not in ('setSetting', 'resume', 'reset', 'reversiPlay', 'redraw', 'undo'):
        return JsonResponse({'auth': '', 'callbacks': {'funcs': {}}})
    setting = None
    move = None
    try:
        if func in ('setSetting', 'resume'):
            setting = parse_setting(request.POST.get('para'))
        elif func == 'reversiPlay':
            move = parse_int(request.POST.get('y')), parse_int(request.POST.get('x'))
    except ValueError:
        return JsonResponse({'auth': '', 'callbacks': {}}, status=400)
    found = True
    try:
        rvPlay = load_play(request.session.get('rvPlay'))
    except ValueError:
        try:
            rvPlay = decode_game(request.COOKIES.get(COOKIE_NAME, ''))
        except ValueError:
            # A new game here would answer for the lost one, so let the page start it with setSetting.
            if func in ('reversiPlay', 'reset', 'redraw', 'undo'):
                return JsonResponse({'auth': '', 'callbacks': {}}, status=409)
            rvPlay = ReversiPlay.ReversiPlay()
            found = False
    # コールバック登録
    rvPlay.mDelegate = frc

    if func == 'setSetting' or (func == 'resume' and not (found and rvPlay.canContinue(setting))):
        rvPlay.mSetting = setting
        rvPlay.reset()
        resJson['auth'] = '[SUCCESS]'
    elif (func == 'reset'):
        rvPlay.reset()
        resJson['auth'] = '[SUCCESS]'
    elif (func == 'reversiPlay'):
        rvPlay.play(*move)
        resJson['auth'] = '[SUCCESS]'
    elif func == 'resume' or func == 'redraw':
        if func == 'resume':
            rvPlay.mSetting = setting
            rvPlay.setSpeedIntervals()
        rvPlay.redraw()
        resJson['auth'] = '[SUCCESS]'
    elif func == 'undo':
        rvPlay.undo()
        resJson['auth'] = '[SUCCESS]'

    resJson['callbacks'] = frc.callbacks
    request.session['rvPlay'] = dump_play(rvPlay)
    response = JsonResponse(resJson)
    if rvPlay.ended():
        response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, samesite='Lax')
    else:
        response.set_cookie(COOKIE_NAME, encode_game(rvPlay), max_age=COOKIE_MAX_AGE,
                            path=COOKIE_PATH, secure=settings.SESSION_COOKIE_SECURE,
                            httponly=True, samesite='Lax')
    return response
