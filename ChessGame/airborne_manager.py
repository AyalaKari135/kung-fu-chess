class AirborneManager:
    def __init__(self):
        self.airborne_pieces = {}
    def add(self, row, col, piece): self.airborne_pieces[(row, col)] = piece
    def is_airborne(self, row, col): return (row, col) in self.airborne_pieces
    def remove(self, row, col): 
        if (row, col) in self.airborne_pieces: del self.airborne_pieces[(row, col)]
    def get_piece(self, row, col): return self.airborne_pieces.get((row, col))