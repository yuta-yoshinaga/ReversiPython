import os

from django.views.decorators.csrf import csrf_protect
from django.shortcuts import render
from django.http import Http404, HttpResponse
from django.http.response import JsonResponse
from django.conf import settings
from .usecase.interactor import Interactor
from .adapter.json_presenter import JsonPresenter
from .session_state import dump_play, load_play
from .game_cookie import COOKIE_NAME, COOKIE_PATH, COOKIE_MAX_AGE, decode_game, encode_game
from .setting_input import parse_int, parse_setting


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
    try:
        rvPlay = load_play(request.session.get('rvPlay'))
    except ValueError:
        try:
            rvPlay = decode_game(request.COOKIES.get(COOKIE_NAME, ''))
        except ValueError:
            # A new game here would answer for the lost one, so let the page start it with setSetting.
            if func in ('reversiPlay', 'reset', 'redraw', 'undo'):
                return JsonResponse({'auth': '', 'callbacks': {}}, status=409)
            rvPlay = None
    presenter = JsonPresenter()
    interactor = Interactor(rvPlay, presenter)
    if func == 'setSetting':
        interactor.set_setting(setting)
    elif func == 'resume':
        interactor.resume(setting)
    elif func == 'reset':
        interactor.reset()
    elif func == 'reversiPlay':
        interactor.play(*move)
    elif func == 'redraw':
        interactor.redraw()
    elif func == 'undo':
        interactor.undo()
    rvPlay = interactor.game
    response = JsonResponse(presenter.response())
    request.session['rvPlay'] = dump_play(rvPlay)
    if rvPlay.ended():
        response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, samesite='Lax')
    else:
        response.set_cookie(COOKIE_NAME, encode_game(rvPlay), max_age=COOKIE_MAX_AGE,
                            path=COOKIE_PATH, secure=settings.SESSION_COOKIE_SECURE,
                            httponly=True, samesite='Lax')
    return response
