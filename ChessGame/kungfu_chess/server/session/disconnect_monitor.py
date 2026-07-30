import asyncio
import logging

log = logging.getLogger("server")
RESIGN_COUNTDOWN = 20


async def run_disconnect_monitor(room, disconnected_color: str, end_game_fn) -> None:
    log.info(f"Auto-resign countdown started for {disconnected_color}")
    for remaining in range(RESIGN_COUNTDOWN, 0, -1):
        await room.broadcast({
            "type": "countdown",
            "seconds": remaining,
            "disconnected_color": disconnected_color,
        })
        await asyncio.sleep(1)
    winner = "b" if disconnected_color == "w" else "w"
    await end_game_fn(room, winner)
