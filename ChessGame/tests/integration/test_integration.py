import unittest
from kungfu_chess.texttests.script_runner import ScriptRunner


class TestIntegration(unittest.TestCase):

    def run_script(self, script):
        return ScriptRunner().run(script)

    def test_board_parsing(self):
        result = self.run_script(
            "Board\n. . .\n. wK .\n. . .\n\nprint board"
        )
        self.assertEqual(result[0], ". . .\n. wK .\n. . .")

    def test_rook_moves(self):
        result = self.run_script(
            "Board\nwR . .\n. . .\n. . bK\n\nclick 50 50\nclick 250 50\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . wR\n. . .\n. . bK")

    def test_board_unchanged_before_arrival(self):
        result = self.run_script(
            "Board\nwR . .\n. . .\n. . bK\n\nclick 50 50\nclick 250 50\nwait 1000\nprint board"
        )
        self.assertEqual(result[0], "wR . .\n. . .\n. . bK")

    def test_illegal_move_board_unchanged(self):
        result = self.run_script(
            "Board\nwR wP .\n. . .\n. . bK\n\nclick 50 50\nclick 250 50\nwait 3000\nprint board"
        )
        self.assertEqual(result[0], "wR wP .\n. . .\n. . bK")

    def test_capture(self):
        result = self.run_script(
            "Board\nwR . bP\n. . .\n. . bK\n\nclick 50 50\nclick 250 50\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . wR\n. . .\n. . bK")

    def test_king_capture_game_over(self):
        result = self.run_script(
            "Board\nwR . bK\n\nclick 50 50\nclick 250 50\nwait 2000\nprint board\nclick 250 50\nclick 50 50\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . wR")
        self.assertEqual(result[1], ". . wR")

    def test_motion_in_progress_blocks_second_move(self):
        result = self.run_script(
            "Board\nwR . . wB\n\nclick 50 50\nclick 250 50\nclick 350 50\nclick 150 50\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . wR wB")

    def test_bishop_moves(self):
        result = self.run_script(
            "Board\nwB . .\n. . .\n. . bK\n\nclick 50 50\nclick 250 250\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . .\n. . .\n. . wB")

    def test_knight_moves(self):
        result = self.run_script(
            "Board\nwN . . .\n. . . .\n. . . .\n. . . bK\n\nclick 50 50\nclick 150 250\nwait 2000\nprint board"
        )
        self.assertEqual(result[0], ". . . .\n. . . .\n. wN . .\n. . . bK")

    def test_pawn_moves(self):
        result = self.run_script(
            "Board\n. . .\nwP . .\n. . bK\n\nclick 50 150\nclick 50 50\nwait 1000\nprint board"
        )
        self.assertEqual(result[0], "wP . .\n. . .\n. . bK")


if __name__ == '__main__':
    unittest.main()
