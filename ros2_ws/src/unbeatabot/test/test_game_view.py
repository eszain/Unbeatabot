"""The game screen, without ROS: drawing every state, clicks and keys."""
import numpy as np
import pytest

pytest.importorskip('cv2')

from unbeatabot.game_view import (SHAPES, _grid, click_action, disagreements, headline,  # noqa: E402
                                  key_action, render, square_at)

STATES = ['SETUP', 'PLAYER_TURN', 'ROBOT_TURN', 'PICK_HELP', 'PLACE_HELP', 'BOARD_HELP', 'GAME_OVER']


def state(name='PLAYER_TURN', board='X O  X   ', target=None, result=None, message='Your turn'):
    return {'board': board, 'player': 'X', 'robot': 'O', 'state': name, 'robot_target': target,
            'message': message, 'result': result, 'score': {'player': 1, 'robot': 2, 'draw': 3}}


def centre_of(square, size):
    left, top, cell = _grid(size)
    row, col = divmod(square - 1, 3)
    return left + col * cell + cell // 2, top + row * cell + cell // 2


@pytest.mark.parametrize('name', STATES)
@pytest.mark.parametrize('camera', [None, 'X O  XX  '])
def test_every_state_renders(name, camera):
    img = render(state(name, target=5, result='robot'), 600, camera)
    assert img.ndim == 3 and img.shape[2] == 3 and img.shape[1] >= 600 and img.dtype == np.uint8


def test_before_the_first_state_it_waits():
    assert render(None, 400).shape[1] == 400
    assert 'Waiting' in headline(None)[0]


def test_an_x_on_square_5_is_drawn_in_the_middle():
    size = 600
    x, y = centre_of(5, size)
    with_x = render(state(board='    X    '), size)
    without = render(state(board=' ' * 9), size)
    patch = with_x[y - 8:y + 8, x - 8:x + 8].reshape(-1, 3)
    assert any(np.abs(pixel.astype(int) - SHAPES['X']).sum() < 60 for pixel in patch)
    assert not np.array_equal(with_x[y - 8:y + 8, x - 8:x + 8], without[y - 8:y + 8, x - 8:x + 8])


def test_square_at_maps_clicks_and_ignores_the_margins():
    size = 600
    for square in range(1, 10):
        assert square_at(*centre_of(square, size), size) == square
    left, top, cell = _grid(size)
    assert square_at(left - 1, top + 5, size) is None
    assert square_at(left + 5, top + 3 * cell + 2, size) is None
    assert square_at(size + 50, 50, size) is None


def test_a_click_plays_only_a_free_square_on_the_players_turn():
    size = 600
    assert click_action(state(), *centre_of(2, size), size) == ('player_move', 2)
    assert click_action(state(), *centre_of(1, size), size) is None          # taken
    assert click_action(state('ROBOT_TURN'), *centre_of(2, size), size) is None
    assert click_action(None, *centre_of(2, size), size) is None


def test_keys_start_a_new_game_resume_or_quit_only_when_they_mean_something():
    assert key_action(state('GAME_OVER'), ord('n')) == 'new_game'
    assert key_action(state('PLAYER_TURN'), ord('N')) is None
    for name in ('PICK_HELP', 'PLACE_HELP', 'BOARD_HELP'):
        assert key_action(state(name), ord('r')) == 'resume'
    assert key_action(state('PLAYER_TURN'), ord('R')) is None
    assert key_action(None, 27) == 'quit' and key_action(state(), ord('q')) == 'quit'


def test_help_states_are_red_and_the_result_is_shown():
    assert headline(state('PICK_HELP'))[1] == (30, 30, 210)
    assert 'robot wins' in headline(state('GAME_OVER', result='robot'))[0]
    assert 'draw' in headline(state('GAME_OVER', result='draw'))[0]
    assert 'square 7' in headline(state('ROBOT_TURN', target=7))[0]


def test_disagreements_are_about_occupancy():
    assert disagreements('X O      ', 'X ?    O ') == {8}
    assert disagreements('X        ', None) == set()
