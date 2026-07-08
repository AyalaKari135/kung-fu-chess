class AirborneManager:
    def __init__(self):
        self.airborne_pieces = {} 

    def add(self, r, c, piece):
        self.airborne_pieces[(r, c)] = piece

    def is_airborne(self, r, c):
        return (r, c) in self.airborne_pieces

    def remove(self, r, c):
        if (r, c) in self.airborne_pieces:
            del self.airborne_pieces[(r, c)]

    def get_piece(self, r, c):
        return self.airborne_pieces.get((r, c))