import unittest
from board import Board, EMPTY_CELL
from airborne_manager import AirborneManager
from piece import (PawnStrategy, RookStrategy, BishopStrategy,
                   QueenStrategy, KnightStrategy, KingStrategy)
from game_manager import GameManager

STRATEGIES = {
    'P': PawnStrategy(), 'N': KnightStrategy(), 'K': KingStrategy(),
    'R': RookStrategy(), 'B': BishopStrategy(), 'Q': QueenStrategy()
}

def make_game(matrix):
    return GameManager(Board([row[:] for row in matrix]), dict(STRATEGIES))

# ─── Board ───────────────────────────────────────────────────────────────────

class TestBoard(unittest.TestCase):

    def test_is_empty_true(self):
        b = Board([[EMPTY_CELL]])
        self.assertTrue(b.is_empty(0, 0))

    def test_is_empty_false(self):
        b = Board([['wP']])
        self.assertFalse(b.is_empty(0, 0))

    def test_get_piece(self):
        b = Board([['bR']])
        self.assertEqual(b.get_piece(0, 0), 'bR')

    def test_move_piece(self):
        b = Board([['wR', EMPTY_CELL]])
        b.move_piece(0, 0, 0, 1, 'wR')
        self.assertEqual(b.get_piece(0, 1), 'wR')
        self.assertTrue(b.is_empty(0, 0))

    def test_remove_piece(self):
        b = Board([['wK']])
        b.remove_piece(0, 0)
        self.assertTrue(b.is_empty(0, 0))

    def test_get_rows(self):
        matrix = [['wK', '.']]
        b = Board(matrix)
        self.assertEqual(b.get_rows(), matrix)

    def test_validate_valid(self):
        matrix, err = Board.validate("wK .\n. bK")
        self.assertIsNone(err)
        self.assertEqual(matrix[0][0], 'wK')

    def test_validate_unknown_token(self):
        _, err = Board.validate("wK xX")
        self.assertEqual(err, "ERROR UNKNOWN_TOKEN")

    def test_validate_row_width_mismatch(self):
        _, err = Board.validate("wK .\n.")
        self.assertEqual(err, "ERROR ROW_WIDTH_MISMATCH")

    def test_validate_empty(self):
        matrix, err = Board.validate("   ")
        self.assertIsNone(matrix)
        self.assertIsNone(err)

# ─── AirborneManager ─────────────────────────────────────────────────────────

class TestAirborneManager(unittest.TestCase):

    def setUp(self):
        self.am = AirborneManager()

    def test_add_and_is_airborne(self):
        self.am.add(1, 1, 'wK')
        self.assertTrue(self.am.is_airborne(1, 1))

    def test_not_airborne(self):
        self.assertFalse(self.am.is_airborne(0, 0))

    def test_remove(self):
        self.am.add(0, 0, 'wP')
        self.am.remove(0, 0)
        self.assertFalse(self.am.is_airborne(0, 0))

    def test_remove_nonexistent(self):
        self.am.remove(5, 5)  # לא אמור לזרוק שגיאה

    def test_get_piece(self):
        self.am.add(2, 3, 'bR')
        self.assertEqual(self.am.get_piece(2, 3), 'bR')

    def test_get_piece_missing(self):
        self.assertIsNone(self.am.get_piece(0, 0))

# ─── PawnStrategy ─────────────────────────────────────────────────────────────

class TestPawnStrategy(unittest.TestCase):

    def _board(self, matrix):
        return Board(matrix)

    def test_white_move_forward(self):
        b = self._board([['.'], ['wP'], ['.']])
        self.assertTrue(PawnStrategy().is_legal(1, 0, 0, 0, b, set(), 2, 'w'))

    def test_black_move_forward(self):
        b = self._board([['bP'], ['.']])
        self.assertTrue(PawnStrategy().is_legal(0, 0, 1, 0, b, set(), 0, 'b'))

    def test_white_double_move_from_start(self):
        b = self._board([['.'], ['.'], ['wP']])
        self.assertTrue(PawnStrategy().is_legal(2, 0, 0, 0, b, set(), 2, 'w'))

    def test_white_double_move_blocked(self):
        b = self._board([['.'], ['wP'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(2, 0, 0, 0, b, set(), 2, 'w'))

    def test_white_double_move_already_moved(self):
        b = self._board([['.'], ['.'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(2, 0, 0, 0, b, {(2, 0)}, 2, 'w'))

    def test_white_capture_diagonal(self):
        b = self._board([['bP', '.'], ['.', 'wP']])
        self.assertTrue(PawnStrategy().is_legal(1, 1, 0, 0, b, set(), 1, 'w'))

    def test_white_cannot_capture_same_color(self):
        b = self._board([['wP', '.'], ['.', 'wP']])
        self.assertFalse(PawnStrategy().is_legal(1, 1, 0, 0, b, set(), 1, 'w'))

    def test_white_cannot_move_backward(self):
        b = self._board([['.'], ['wP'], ['.']])
        self.assertFalse(PawnStrategy().is_legal(1, 0, 2, 0, b, set(), 2, 'w'))

    def test_cannot_move_forward_blocked(self):
        b = self._board([['bP'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(1, 0, 0, 0, b, set(), 1, 'w'))

# ─── RookStrategy ─────────────────────────────────────────────────────────────

class TestRookStrategy(unittest.TestCase):

    def test_move_horizontal(self):
        b = Board([['wR', '.', '.']])
        self.assertTrue(RookStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

    def test_move_vertical(self):
        b = Board([['wR'], ['.'], ['.']])
        self.assertTrue(RookStrategy().is_legal(0, 0, 2, 0, b, set(), 0, 'w'))

    def test_blocked_path(self):
        b = Board([['wR', 'wP', '.']])
        self.assertFalse(RookStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

    def test_cannot_move_diagonal(self):
        b = Board([['wR', '.'], ['.', '.']])
        self.assertFalse(RookStrategy().is_legal(0, 0, 1, 1, b, set(), 0, 'w'))

    def test_capture_enemy(self):
        b = Board([['wR', 'bP']])
        self.assertTrue(RookStrategy().is_legal(0, 0, 0, 1, b, set(), 0, 'w'))

    def test_cannot_capture_same_color(self):
        b = Board([['wR', 'wP']])
        self.assertFalse(RookStrategy().is_legal(0, 0, 0, 1, b, set(), 0, 'w'))

# ─── BishopStrategy ───────────────────────────────────────────────────────────

class TestBishopStrategy(unittest.TestCase):

    def test_move_diagonal(self):
        b = Board([['wB', '.', '.'], ['.', '.', '.'], ['.', '.', '.']])
        self.assertTrue(BishopStrategy().is_legal(0, 0, 2, 2, b, set(), 0, 'w'))

    def test_cannot_move_straight(self):
        b = Board([['wB', '.', '.']])
        self.assertFalse(BishopStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

    def test_blocked_diagonal(self):
        b = Board([['wB', '.', '.'], ['.', 'wP', '.'], ['.', '.', '.']])
        self.assertFalse(BishopStrategy().is_legal(0, 0, 2, 2, b, set(), 0, 'w'))

# ─── KnightStrategy ───────────────────────────────────────────────────────────

class TestKnightStrategy(unittest.TestCase):

    def test_valid_l_shape(self):
        b = Board([['.'] * 3, ['.'] * 3, ['.'] * 3])
        self.assertTrue(KnightStrategy().is_legal(0, 0, 2, 1, b, set(), 0, 'w'))

    def test_invalid_move(self):
        b = Board([['.'] * 3, ['.'] * 3, ['.'] * 3])
        self.assertFalse(KnightStrategy().is_legal(0, 0, 2, 2, b, set(), 0, 'w'))

    def test_cannot_capture_same_color(self):
        b = Board([['wN', '.', '.'], ['.', '.', '.'], ['.', 'wP', '.']])
        self.assertFalse(KnightStrategy().is_legal(0, 0, 2, 1, b, set(), 0, 'w'))

# ─── KingStrategy ─────────────────────────────────────────────────────────────

class TestKingStrategy(unittest.TestCase):

    def test_move_one_step(self):
        b = Board([['wK', '.'], ['.', '.']])
        self.assertTrue(KingStrategy().is_legal(0, 0, 1, 1, b, set(), 0, 'w'))

    def test_cannot_move_two_steps(self):
        b = Board([['wK', '.', '.']])
        self.assertFalse(KingStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

    def test_cannot_capture_same_color(self):
        b = Board([['wK', 'wR']])
        self.assertFalse(KingStrategy().is_legal(0, 0, 0, 1, b, set(), 0, 'w'))

# ─── QueenStrategy ────────────────────────────────────────────────────────────

class TestQueenStrategy(unittest.TestCase):

    def test_move_straight(self):
        b = Board([['wQ', '.', '.']])
        self.assertTrue(QueenStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

    def test_move_diagonal(self):
        b = Board([['wQ', '.'], ['.', '.']])
        self.assertTrue(QueenStrategy().is_legal(0, 0, 1, 1, b, set(), 0, 'w'))

    def test_blocked(self):
        b = Board([['wQ', 'wP', '.']])
        self.assertFalse(QueenStrategy().is_legal(0, 0, 0, 2, b, set(), 0, 'w'))

# ─── GameManager ─────────────────────────────────────────────────────────────

class TestGameManagerMove(unittest.TestCase):

    def test_piece_moves_after_wait(self):
        g = make_game([['wR', '.', '.']])
        g.click(50, 50)
        g.click(250, 50)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 2), 'wR')
        self.assertTrue(g.board.is_empty(0, 0))

    def test_illegal_move_not_executed(self):
        g = make_game([['wR', '.'], ['.', '.']])
        g.click(50, 50)
        g.click(150, 150)  # אלכסון - לא חוקי לצריח
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 0), 'wR')

    def test_click_empty_cell_does_nothing(self):
        g = make_game([['wR', '.']])
        g.click(150, 50)  # תא ריק
        self.assertIsNone(g.selected)

    def test_click_out_of_bounds_ignored(self):
        g = make_game([['wR']])
        g.click(999, 999)
        self.assertIsNone(g.selected)

    def test_capture_enemy(self):
        g = make_game([['wR', 'bP']])
        g.click(50, 50)
        g.click(150, 50)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 1), 'wR')

    def test_game_over_on_king_capture(self):
        g = make_game([['wR', 'bK']])
        g.click(50, 50)
        g.click(150, 50)
        g.advance_time(1000)
        self.assertTrue(g.game_over)

    def test_no_move_after_game_over(self):
        g = make_game([['wR', 'bK', '.']])
        g.click(50, 50)
        g.click(150, 50)
        g.advance_time(1000)
        self.assertTrue(g.game_over)
        g.click(50, 50)
        self.assertIsNone(g.selected)

    def test_pawn_promotion_to_queen(self):
        g = make_game([['.','.'], ['wP','.']])
        g.click(50, 150)
        g.click(50, 50)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 0), 'wQ')

    def test_second_click_deselects_on_illegal(self):
        g = make_game([['wR', '.'], ['.', '.']])
        g.click(50, 50)
        g.click(150, 150)
        self.assertIsNone(g.selected)

# ─── GameManager - Jump ───────────────────────────────────────────────────────

class TestGameManagerJump(unittest.TestCase):

    def test_jump_registers_airborne(self):
        g = make_game([['wK', '.']])
        g.jump(50, 50)
        self.assertTrue(g.airborne.is_airborne(0, 0))

    def test_jump_on_empty_cell_ignored(self):
        g = make_game([['.']])
        g.jump(50, 50)
        self.assertFalse(g.airborne.is_airborne(0, 0))

    def test_jump_on_moving_piece_ignored(self):
        g = make_game([['wK', '.']])
        g.moving_pieces.add((0, 0))
        g.jump(50, 50)
        self.assertFalse(g.airborne.is_airborne(0, 0))

    def test_jump_already_airborne_ignored(self):
        g = make_game([['wK', '.']])
        g.jump(50, 50)
        g.jump(50, 50)  # שנייה - אמור להתעלם
        self.assertEqual(len([e for e in g.active_moves if e[2].get('type') == 'land']), 1)

    def test_airborne_piece_lands_after_1000ms(self):
        g = make_game([['wK']])
        g.jump(50, 50)
        g.advance_time(1000)
        self.assertFalse(g.airborne.is_airborne(0, 0))

    def test_airborne_captures_arriving_enemy(self):
        g = make_game([['.', '.', '.'], ['wK', '.', 'bR'], ['.', '.', '.']])
        g.jump(50, 150)
        g.click(250, 150)
        g.click(50, 150)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(1, 0), 'wK')
        self.assertTrue(g.board.is_empty(1, 2))

    def test_enemy_arrives_after_landing_can_capture(self):
        # חיל נוחת לפני שהאויב מגיע - האויב יכול לתפוס רגיל
        g = make_game([['wK', '.', 'bR']])
        g.jump(50, 50)
        g.advance_time(1000)  # wK נוחת קודם
        self.assertFalse(g.airborne.is_airborne(0, 0))
        # עכשיו bR יכול לזוז ולתפוס את wK רגיל
        g.click(250, 50)
        g.click(50, 50)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 0), 'bR')

    def test_airborne_piece_not_moved(self):
        # החיל המעופף נשאר בתאו המקורי
        g = make_game([['.', '.', '.'], ['wK', '.', 'bR'], ['.', '.', '.']])
        g.jump(50, 150)
        g.click(250, 150)
        g.click(50, 150)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(1, 0), 'wK')

    def test_arriving_enemy_removed(self):
        # האויב שמגיע נמחק מהלוח
        g = make_game([['.', '.', '.'], ['wK', '.', 'bR'], ['.', '.', '.']])
        g.jump(50, 150)
        g.click(250, 150)
        g.click(50, 150)
        g.advance_time(1000)
        self.assertTrue(g.board.is_empty(1, 2))

    def test_jump_after_game_over_ignored(self):
        g = make_game([['wR', 'bK']])
        g.click(50, 50)
        g.click(150, 50)
        g.advance_time(1000)
        self.assertTrue(g.game_over)
        g.jump(50, 50)
        self.assertFalse(g.airborne.is_airborne(0, 1))

if __name__ == '__main__':
    unittest.main()
