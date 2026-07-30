"""
Wire protocol constants and message parsing.
All incoming message types and outgoing message builders live here.
"""
from __future__ import annotations

# Incoming message types
CMD_LOGIN = "login"
CMD_PLAY = "play"
CMD_CREATE_ROOM = "create_room"
CMD_JOIN_ROOM = "join_room"
CMD_STEP = "step"
CMD_JUMP = "jump"

# Outgoing message types
MSG_LOGIN_OK = "login_ok"
MSG_LOGIN_FAIL = "login_fail"
MSG_WAITING = "waiting"
MSG_NO_MATCH = "no_match"
MSG_YOUR_COLOR = "your_color"
MSG_START = "start"
MSG_STEP = "step"
MSG_JUMP = "jump"
MSG_REJECTED = "rejected"
MSG_GAME_OVER = "game_over"
MSG_COUNTDOWN = "countdown"
MSG_ROOM_CREATED = "room_created"
MSG_ROOM_JOINED = "room_joined"
MSG_ROOM_ERROR = "room_error"

COLS = "abcdefgh"


def cell_from_str(s: str) -> tuple | None:
    s = s.strip().lower()
    if len(s) != 2 or s[0] not in COLS:
        return None
    try:
        col = COLS.index(s[0])
        row = 8 - int(s[1])
        if not (0 <= row <= 7):
            return None
        return row, col
    except ValueError:
        return None


def pos_to_str(row: int, col: int) -> str:
    return f"{COLS[col]}{8 - row}"
