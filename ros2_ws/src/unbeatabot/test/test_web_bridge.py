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
    for origin in (ORIGIN, 'https://unbeatabot.vercel.app', 'https://unbeatabot.eszain.me'):
        request = urllib.request.Request(
            f'{url}/api/calibration/start',
            method='OPTIONS',
            headers={'Origin': origin, 'Access-Control-Request-Private-Network': 'true'},
        )
        with urllib.request.urlopen(request, timeout=5) as r:
            assert r.status == 204
            assert r.headers['Access-Control-Allow-Origin'] == origin
            assert r.headers['Access-Control-Allow-Private-Network'] == 'true'
            assert 'POST' in r.headers['Access-Control-Allow-Methods']
            assert 'Content-Type' in r.headers['Access-Control-Allow-Headers']


def _synthetic_scene():
    """Return (markers_payload, true_arm_xyz) for a realistic board + 2 piece markers."""
    from unbeatabot.markers import Layout

    layout = Layout.load(learned=False)
    square_size = 0.11
    table_z = -0.002
    cam = (0.73, -0.06, 0.31)

    def board_to_arm(u, v, z=table_z):
        return [0.18 + v, -0.16 + u, z]

    def arm_to_pixel(xyz):
        x, y, z = xyz
        t = (cam[2] - table_z) / (cam[2] - z)
        xt = cam[0] + t * (x - cam[0])
        yt = cam[1] + t * (y - cam[1])
        return [640.0 + yt * 900.0, 200.0 + xt * 900.0]

    markers = {}
    arm_xyz = {}
    for marker_id, (u, v) in layout.fixed_points().items():
        xyz = board_to_arm(u, v, table_z)
        arm_xyz[marker_id] = xyz
        markers[str(marker_id)] = arm_to_pixel(xyz)

    # Add two raised piece markers beside the board (X id=20, O id=30)
    x_xyz = [0.22, -0.26, table_z + 0.023]
    o_xyz = [0.42, -0.26, table_z + 0.021]
    arm_xyz[20] = x_xyz
    arm_xyz[30] = o_xyz
    markers['20'] = arm_to_pixel(x_xyz)
    markers['30'] = arm_to_pixel(o_xyz)
    return markers, arm_xyz


def test_calibration_requires_six_square_markers(tmp_path):
    hub = Hub()
    actions = {'move': lambda s: None, 'new_game': lambda: None, 'resume': lambda: None}
    server = make_server(hub, actions, '127.0.0.1', 0, directory=str(tmp_path))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_address[1]}'
        markers, _ = _synthetic_scene()
        # Keep only 4 squares (not enough for learn_board which needs >= 6)
        few = {k: markers[k] for k in ('0', '1', '2', '3', '10', '11', '12', '13')}
        status, body = post(f'{url}/api/calibration/start', {'markers': few})
        assert status == 400
        assert 'at least 6' in body['error']
    finally:
        server.shutdown()


def test_interactive_calibration_start_record_skip_finish(tmp_path):
    import yaml
    from unbeatabot.markers import Calibration

    tray = [[0.18, -0.26, -0.002], [0.26, -0.26, -0.002], [0.34, -0.26, -0.002], [0.42, -0.26, -0.002]]
    cal_file = tmp_path / 'calibration.yaml'
    cal_file.write_text(yaml.safe_dump({'square_size': 0.1, 'corner_1': [0, 0, 0],
                                        'corner_3': [0, 0.3, 0], 'corner_7': [0.3, 0, 0], 'tray': tray}))

    markers, arm_xyz = _synthetic_scene()
    tool_queue = []

    hub = Hub()
    actions = {
        'move': lambda s: None,
        'new_game': lambda: None,
        'resume': lambda: None,
        'look': lambda: markers,
        'get_tool': lambda: tool_queue.pop(0),
    }
    server = make_server(hub, actions, '127.0.0.1', 0, directory=str(tmp_path))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_address[1]}'

        # 1. Start session using actions['look']
        status, state = post(f'{url}/api/calibration/start', {})
        assert status == 200
        assert state['minBoard'] == 4
        assert state['boardCount'] == 13
        assert state['pieceCount'] == 2
        assert state['canFinish'] is False
        assert state['currentIndex'] == 0
        assert [s['id'] for s in state['steps'][:4]] == [0, 1, 2, 3]
        assert all(s['required'] and s['kind'] == 'board' for s in state['steps'][:4])
        assert [s['id'] for s in state['steps'][-2:]] == [20, 30]

        # 2. Cannot finish before 4 board markers recorded
        status, err = post(f'{url}/api/calibration/finish', {})
        assert status == 400 and 'at least 4' in err['error']

        # 3. Skip marker 0, record markers 1, 2, 3 via /get_tool, then re-record skipped marker 0 with explicit xyz
        status, state = post(f'{url}/api/calibration/skip', {})
        assert status == 200
        assert state['steps'][0]['status'] == 'skipped'
        assert state['currentIndex'] == 1

        for marker_id in (1, 2, 3):
            tool_queue.append(arm_xyz[marker_id])
            status, state = post(f'{url}/api/calibration/record', {})
            assert status == 200
            assert state['recorded']['markerId'] == marker_id
        assert state['recordedBoard'] == 3
        assert state['canFinish'] is False

        status, state = post(f'{url}/api/calibration/record', {'markerId': 0, 'xyz': arm_xyz[0]})
        assert status == 200
        assert state['recordedBoard'] == 4
        assert state['canFinish'] is True
        assert state['steps'][0]['status'] == 'recorded'

        # 4. Record piece markers 20 (X) and 30 (O)
        for marker_id in (20, 30):
            tool_queue.append(arm_xyz[marker_id])
            status, state = post(f'{url}/api/calibration/record', {'markerId': marker_id})
            assert status == 200
        assert state['recordedPieces'] == 2

        # 5. Finish calibration and verify marker_calibration.yaml + calibration.yaml
        status, finished = post(f'{url}/api/calibration/finish', {})
        assert status == 200
        assert finished['ok'] is True
        assert abs(finished['summary']['squareSize'] - 0.11) < 0.002
        assert abs(finished['summary']['tableZ'] - (-0.002)) < 0.001
        assert abs(finished['summary']['xHeight'] - 0.023) < 0.002
        assert abs(finished['summary']['oHeight'] - 0.021) < 0.002
        assert finished['summary']['camera'] is not None

        marker_cal_path = tmp_path / 'marker_calibration.yaml'
        assert marker_cal_path.exists()
        saved_marker_cal = yaml.safe_load(marker_cal_path.read_text())
        assert 'planes' in saved_marker_cal and 'camera' in saved_marker_cal and 'board' in saved_marker_cal
        loaded = Calibration.load(str(marker_cal_path))
        assert loaded.corrects_height()

        updated_cal = yaml.safe_load(cal_file.read_text())
        assert updated_cal['tray'] == tray
        assert abs(updated_cal['square_size'] - 0.11) < 0.002
        assert set(updated_cal) >= {'corner_1', 'corner_3', 'corner_7', 'corner_9'}

        with urllib.request.urlopen(urllib.request.Request(f'{url}/api/calibration', headers={'Origin': ORIGIN}), timeout=5) as r:
            served = json.load(r)
        assert served == finished['calibration']
        assert served['tray'] == 4
    finally:
        server.shutdown()
