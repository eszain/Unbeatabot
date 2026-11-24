from unbeatabot.board import load_yaml
from unbeatabot.teach import check, save, teach

CAL = {'square_size': 0.1,
       'corner_1': [0.3, -0.15, 0.0], 'corner_3': [0.3, 0.15, 0.0], 'corner_7': [0.6, -0.15, 0.0],
       'tray': [[0.2, 0.25, 0.0], [0.25, 0.25, 0.0]]}


def test_teach_records_each_point_and_keeps_skipped_ones():
    positions = iter([(0.31, -0.14, 0.01), (0.31, 0.16, 0.012),
                      (0.61, -0.14, 0.00904), (0.2, 0.3, 0.0)])
    # bad size, size in cm by mistake, real size, three corners, tray spot 1, skip tray spot 2
    answers = iter(['abc', '10', '0.101', '', '', '', '', 's'])
    cal = teach(CAL, lambda: next(positions), lambda prompt: next(answers))
    assert cal['square_size'] == 0.101
    assert cal['corner_3'] == [0.31, 0.16, 0.012]
    assert cal['corner_7'] == [0.61, -0.14, 0.009]           # rounded to 0.1 mm
    assert cal['tray'] == [[0.2, 0.3, 0.0], [0.25, 0.25, 0.0]]
    assert CAL['corner_1'] == [0.3, -0.15, 0.0]              # the input is not changed


def test_enter_keeps_the_square_size():
    cal = teach(CAL, lambda: (0.0, 0.0, 0.0), lambda prompt: 's' if 'fingertips' in prompt else '')
    assert cal == CAL


def test_check_catches_badly_taught_corners():
    assert check(CAL) == []
    assert len(check(dict(CAL, square_size=0.12))) == 2       # ruler and arm disagree
    assert any('degrees' in w for w in check(dict(CAL, corner_7=[0.6, 0.0, 0.0])))
    assert check(dict(CAL, corner_3=CAL['corner_1']))         # Enter pressed without moving the arm


def test_save_round_trips(tmp_path):
    path = tmp_path / 'calibration.yaml'
    save(CAL, path)
    assert load_yaml(path) == CAL
    assert path.read_text().startswith('# Board and tray positions')
