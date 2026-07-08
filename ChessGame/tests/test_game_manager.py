import unittest
from board import Board
from game_manager import GameManager
from piece import (PawnStrategy, RookStrategy, BishopStrategy,
                   QueenStrategy, KnightStrategy, KingStrategy)

STRATEGIES = {
    'P': PawnStrategy(), 'N': KnightStrategy(), 'K': KingStrategy(),
    'R': RookStrategy(), 'B': BishopStrategy(), 'Q': QueenStrategy()
}

def make_game(matrix):
    return GameManager(Board([row[:] for row in matrix]), dict(STRATEGIES))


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
        g.click(150, 150)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 0), 'wR')

    def test_click_empty_cell_does_nothing(self):
        g = make_game([['wR', '.']])
        g.click(150, 50)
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
        from game_manager import Landing
        g = make_game([['wK', '.']])
        g.jump(50, 50)
        g.jump(50, 50)
        self.assertEqual(len([e for e in g.active_moves if isinstance(e[2], Landing)]), 1)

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

    def test_airborne_piece_not_moved(self):
        g = make_game([['.', '.', '.'], ['wK', '.', 'bR'], ['.', '.', '.']])
        g.jump(50, 150)
        g.click(250, 150)
        g.click(50, 150)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(1, 0), 'wK')

    def test_arriving_enemy_removed(self):
        g = make_game([['.', '.', '.'], ['wK', '.', 'bR'], ['.', '.', '.']])
        g.jump(50, 150)
        g.click(250, 150)
        g.click(50, 150)
        g.advance_time(1000)
        self.assertTrue(g.board.is_empty(1, 2))

    def test_enemy_arrives_after_landing_can_capture(self):
        g = make_game([['wK', '.', 'bR']])
        g.jump(50, 50)
        g.advance_time(1000)
        self.assertFalse(g.airborne.is_airborne(0, 0))
        g.click(250, 50)
        g.click(50, 50)
        g.advance_time(1000)
        self.assertEqual(g.board.get_piece(0, 0), 'bR')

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
