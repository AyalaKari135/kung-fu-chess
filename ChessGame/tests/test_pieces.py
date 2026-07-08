import unittest
from board import Board
from piece import (PawnStrategy, RookStrategy, BishopStrategy,
                   QueenStrategy, KnightStrategy, KingStrategy)


class TestPawnStrategy(unittest.TestCase):

    def test_white_move_forward(self):
        b = Board([['.'], ['wP'], ['.']])
        self.assertTrue(PawnStrategy().is_legal(1, 0, 0, 0, b, set(), 2, 'w'))

    def test_black_move_forward(self):
        b = Board([['bP'], ['.']])
        self.assertTrue(PawnStrategy().is_legal(0, 0, 1, 0, b, set(), 0, 'b'))

    def test_white_double_move_from_start(self):
        b = Board([['.'], ['.'], ['wP']])
        self.assertTrue(PawnStrategy().is_legal(2, 0, 0, 0, b, set(), 2, 'w'))

    def test_white_double_move_blocked(self):
        b = Board([['.'], ['wP'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(2, 0, 0, 0, b, set(), 2, 'w'))

    def test_white_double_move_already_moved(self):
        b = Board([['.'], ['.'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(2, 0, 0, 0, b, {(2, 0)}, 2, 'w'))

    def test_white_capture_diagonal(self):
        b = Board([['bP', '.'], ['.', 'wP']])
        self.assertTrue(PawnStrategy().is_legal(1, 1, 0, 0, b, set(), 1, 'w'))

    def test_white_cannot_capture_same_color(self):
        b = Board([['wP', '.'], ['.', 'wP']])
        self.assertFalse(PawnStrategy().is_legal(1, 1, 0, 0, b, set(), 1, 'w'))

    def test_white_cannot_move_backward(self):
        b = Board([['.'], ['wP'], ['.']])
        self.assertFalse(PawnStrategy().is_legal(1, 0, 2, 0, b, set(), 2, 'w'))

    def test_cannot_move_forward_blocked(self):
        b = Board([['bP'], ['wP']])
        self.assertFalse(PawnStrategy().is_legal(1, 0, 0, 0, b, set(), 1, 'w'))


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


if __name__ == '__main__':
    unittest.main()
