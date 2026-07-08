import unittest
from airborne_manager import AirborneManager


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
        self.am.remove(5, 5)

    def test_get_piece(self):
        self.am.add(2, 3, 'bR')
        self.assertEqual(self.am.get_piece(2, 3), 'bR')

    def test_get_piece_missing(self):
        self.assertIsNone(self.am.get_piece(0, 0))


if __name__ == '__main__':
    unittest.main()
