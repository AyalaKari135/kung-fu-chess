from dataclasses import dataclass


# A board cell identified by row and column. Pure value object — no pixels or rules.
@dataclass(frozen=True)
class Position:
    row: int
    col: int

    def __repr__(self):
        return f"Position(row={self.row}, col={self.col})"
