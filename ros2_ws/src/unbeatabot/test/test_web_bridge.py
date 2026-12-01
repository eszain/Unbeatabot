import json
import os
import threading
import urllib.error
import urllib.request

import pytest

from unbeatabot.web_bridge import Hub, make_server, read_calibration

ORIGIN = 'http://localhost:3000'
CONFIG = os.path.join(os.path.dirname(__file__), '..', 'config')


@pytest.fixture
def bridge():
    hub, calls = Hub(), []
    actions = {'move': lambda s: calls.append(('move', s)), 'new_game': lambda: calls.append(('new_game',)),
               'resume': lambda: calls.append(('resume',))}
    server = make_server(hub, actions, '127.0.0.1', 0, directory=CONFIG)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield hub, calls, f'http://127.0.0.1:{server.server_address[1]}'
    server.shutdown()


def post(url, body=None, origin=ORIGIN):
    request = urllib.request.Request(url, data=json.dumps(body or {}).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', **({'Origin': origin} if origin else {})})
    try:
        with urllib.request.urlopen(request, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_a_move_new_game_and_resume_reach_the_ros_actions(bridge):
    _, calls, url = bridge
    assert post(f'{url}/api/player_move', {'square': 5}) == (200, {'ok': True})
    assert post(f'{url}/api/new_game')[0] == 200
    assert post(f'{url}/api/resume')[0] == 200
    assert calls == [('move', 5), ('new_game',), ('resume',)]


@pytest.mark.parametrize('body', [{'square': 0}, {'square': 10}, {'square': '5'}, {'square': True}, {}, {'square': 2.5}])
def test_a_bad_square_is_refused(bridge, body):
    _, calls, url = bridge
    assert post(f'{url}/api/player_move', body)[0] == 400
    assert calls == []


def test_another_websites_origin_cannot_move_the_arm(bridge):
    _, calls, url = bridge
    assert post(f'{url}/api/player_move', {'square': 5}, origin='https://evil.example')[0] == 403
    assert calls == []
    assert post(f'{url}/api/player_move', {'square': 5}, origin=None)[0] == 200     # curl and ros tools carry no origin


def test_the_event_stream_starts_with_the_current_state_and_status_then_follows(bridge):
    hub, _, url = bridge
    hub.set_state('{"board": "X        "}')
    request = urllib.request.Request(f'{url}/api/events', headers={'Origin': ORIGIN})
    with urllib.request.urlopen(request, timeout=5) as stream:
        assert stream.headers['Content-Type'] == 'text/event-stream'
        assert stream.headers['Access-Control-Allow-Origin'] == ORIGIN
        first = [stream.readline().decode() for _ in range(6)]
        assert first[0:2] == ['event: state\n', 'data: {"board": "X        "}\n']
        assert first[3] == 'event: status\n' and json.loads(first[4][len('data: '):])['game'] is False
        hub.set_status(game=True, camera=True, seen='X O      ')
        lines = [stream.readline().decode() for _ in range(3)]
        assert lines[0] == 'event: status\n'
        assert json.loads(lines[1][len('data: '):]) == {'game': True, 'arm': False, 'camera': True, 'seen': 'X O      '}


def test_the_saved_calibration_is_served(bridge):
    _, _, url = bridge
    with urllib.request.urlopen(urllib.request.Request(f'{url}/api/calibration', headers={'Origin': ORIGIN}), timeout=5) as r:
        data = json.load(r)
    assert data == read_calibration(CONFIG)
    assert data['source'] == 'robot' and 0.10 < data['squareSize'] < 0.12 and set(data['corners']) >= {'corner_1', 'corner_3'}
    assert data['tray'] >= 4


def test_unknown_paths_and_preflight(bridge):
    _, _, url = bridge
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(f'{url}/api/nope', timeout=5)
    assert error.value.code == 404
    request = urllib.request.Request(f'{url}/api/player_move', method='OPTIONS', headers={'Origin': ORIGIN})
    with urllib.request.urlopen(request, timeout=5) as r:
        assert r.status == 204 and r.headers['Access-Control-Allow-Origin'] == ORIGIN
