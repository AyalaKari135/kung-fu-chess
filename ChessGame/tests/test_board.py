import unittest
from board import Board, EMPTY_CELL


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


if __name__ == '__main__':
    unittest.main()
