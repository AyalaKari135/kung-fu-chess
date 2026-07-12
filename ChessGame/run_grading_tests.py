import subprocess

def test(name, inp, expected):
    r = subprocess.run(['python', 'main.py'], input=inp, capture_output=True, text=True)
    actual = r.stdout.strip()
    ok = actual == expected
    print(('PASS' if ok else 'FAIL') + ' ' + name)
    if not ok:
        print('  expected:', repr(expected))
        print('  actual:  ', repr(actual))
        if r.stderr:
            print('  stderr:  ', r.stderr.strip())

# Original tests
test('parse_rectangular_board_3x4', 'Board:\nwK . . bK\n. . . .\nwR . . bR\nCommands:\nprint board', 'wK . . bK\n. . . .\nwR . . bR')
test('parse_piece_tokens_and_colors', 'Board:\nwK . bQ\n. wN .\nbP . wR\nCommands:\nprint board', 'wK . bQ\n. wN .\nbP . wR')
test('reject_unknown_token', 'Board:\nwK xZ\n. .\nCommands:\n', 'ERROR UNKNOWN_TOKEN')
test('reject_row_width_mismatch', 'Board:\nwK . .\n. bK\nCommands:\n', 'ERROR ROW_WIDTH_MISMATCH')
test('select_piece_by_center_click', ' Board:\nwK . .\n. . .\n. . .\nCommands:\nclick 50 50\nclick 150 150\nwait 1000\nprint board', '. . .\n. wK .\n. . .')
test('click_empty_cell_does_not_select', ' Board:\nwK . .\n. . .\n. . .\nCommands:\nclick 150 150\nclick 250 250\nwait 1000\nprint board', 'wK . .\n. . .\n. . .')
test('click_outside_board_is_ignored', ' Board:\nwK . .\n. . .\n. . .\nCommands:\nclick 350 50\nclick -10 50\nprint board', 'wK . .\n. . .\n. . .')
test('clicking_another_piece_replaces_selection', ' Board:\nwR . wK\n. . .\nCommands:\nclick 50 50\nclick 250 50\nclick 250 150\nwait 1000\nprint board', 'wR . .\n. . wK')
test('king_one_step_valid', ' Board:\nwK . .\n. . .\n. . .\nCommands:\nclick 50 50\nclick 150 150\nwait 1000\nprint board', '. . .\n. wK .\n. . .')
test('rook_straight_valid', ' Board:\nwR . .\nCommands:\nclick 50 50\nclick 250 50\nwait 2000\nprint board', '. . wR')
test('bishop_diagonal_valid', ' Board:\nwB . .\n. . .\n. . .\nCommands:\nclick 50 50\nclick 250 250\nwait 2000\nprint board', '. . .\n. . .\n. . wB')
test('knight_L_valid', ' Board:\nwN . .\n. . .\n. . .\nCommands:\nclick 50 50\nclick 150 250\nwait 3000\nprint board', '. . .\n. . .\n. wN .')
test('rook_blocked_by_own_piece', ' Board:\nwR wP .\nCommands:\nclick 50 50\nclick 250 50\nwait 2000\nprint board', 'wR wP .')
test('knight_jumps_over_blockers', ' Board:\nwN wP .\nwP . .\n. . .\nCommands:\nclick 50 50\nclick 150 250\nwait 3000\nprint board', '. wP .\nwP . .\n. wN .')

# New tests
test('white_pawn_double_from_start_valid',
    ' Board:\n. . .\n. . .\n. . .\n. wP .\n. . .\nCommands:\nclick 150 350\nclick 150 150\nwait 2000\nprint board',
    '. . .\n. wP .\n. . .\n. . .\n. . .')

test('black_pawn_double_from_start_valid',
    ' Board:\n. . .\n. bP .\n. . .\n. . .\n. . .\nCommands:\nclick 150 150\nclick 150 350\nwait 2000\nprint board',
    '. . .\n. . .\n. . .\n. bP .\n. . .')

test('white_pawn_promotes_to_queen',
    ' Board:\n. . .\n. wP .\nCommands:\nclick 150 150\nclick 150 50\nwait 1000\nprint board',
    '. wQ .\n. . .')

test('black_pawn_promotes_to_queen',
    ' Board:\n. bP .\n. . .\nCommands:\nclick 150 50\nclick 150 150\nwait 1000\nprint board',
    '. . .\n. bQ .')

test('promoted_queen_moves_diagonal',
    ' Board:\n. . .\n. wP .\n. . .\nCommands:\nclick 150 150\nclick 150 50\nwait 1000\nclick 150 50\nclick 250 150\nwait 1000\nprint board',
    '. . .\n. . wQ\n. . .')

test('airborne_piece_captures_arriving_enemy',
    ' Board:\n. . .\nwK bR .\n. . .\nCommands:\njump 50 150\nclick 150 150\nclick 50 150\nwait 1000\nprint board',
    '. . .\nwK . .\n. . .')
