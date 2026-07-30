import asyncio
import json
import logging
import queue
import threading

import websockets

from kungfu_chess.client.config import SERVER_URL

log = logging.getLogger("client")


class NetworkClient:
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password
        self.color: str | None = None
        self.rating: int | None = None
        self.registered: bool = False
        self.black_name: str = "Player 1"
        self.white_name: str = "Player 2"
        self.countdown: int | None = None
        self.send_queue: queue.Queue = queue.Queue()
        self.recv_queue: queue.Queue = queue.Queue()
        self._login_ok = threading.Event()
        self._started = threading.Event()
        self._no_match = threading.Event()
        self._room_created = threading.Event()
        self._room_joined = threading.Event()
        self._room_error = threading.Event()
        self.room_id: str | None = None
        self.room_color: str | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self): self._thread.start()
    def wait_login(self, timeout=10.0) -> bool: return self._login_ok.wait(timeout)
    def wait_started(self, timeout=65.0) -> bool: return self._started.wait(timeout)
    def send_play(self): self.send_queue.put({"type": "play"})
    def send_create_room(self): self.send_queue.put({"type": "create_room"})
    def send_join_room(self, room_id: str): self.send_queue.put({"type": "join_room", "room_id": room_id})
    def send_jump(self, pos_str: str): self.send_queue.put({"type": "jump", "pos": pos_str})

    def send_step(self, from_str: str, to_str: str, piece_id: str = "", final_dest: str = ""):
        self.send_queue.put({"type": "step", "from": from_str, "to": to_str,
                             "piece_id": piece_id, "final_dest": final_dest or to_str})

    def _run(self): asyncio.run(self._connect())

    async def _connect(self):
        try:
            async with websockets.connect(SERVER_URL) as ws:
                log.info(f"Connected to server as {self.username}")
                await ws.send(json.dumps({"type": "login",
                                          "username": self.username,
                                          "password": self.password}))
                raw = await ws.recv()
                msg = json.loads(raw)
                if msg.get("type") == "login_ok":
                    self.rating = msg["rating"]
                    self.registered = msg.get("registered", False)
                    self._login_ok.set()
                else:
                    log.warning(f"Login failed: {msg.get('reason', 'unknown')}")
                    return
                play_msg = await asyncio.get_event_loop().run_in_executor(
                    None, self.send_queue.get)
                await ws.send(json.dumps(play_msg))
                await asyncio.gather(self._sender(ws), self._receiver(ws))
        except Exception as e:
            print(f"Connection error: {e}")

    async def _sender(self, ws):
        loop = asyncio.get_event_loop()
        while True:
            try:
                msg = await loop.run_in_executor(None, self.send_queue.get)
                await ws.send(json.dumps(msg))
            except Exception:
                break

    async def _receiver(self, ws):
        async for raw in ws:
            msg = json.loads(raw)
            t = msg.get("type")
            if t == "start":
                self.black_name = msg.get("black", "Player 1")
                self.white_name = msg.get("white", "Player 2")
                self._started.set()
            elif t == "your_color":
                self.color = msg["color"]
            elif t == "no_match":
                self._no_match.set()
            elif t == "room_created":
                self.room_id = msg.get("room_id")
                self._room_created.set()
            elif t == "room_joined":
                self.room_id = msg.get("room_id")
                self.room_color = msg.get("color")
                self._room_joined.set()
            elif t == "room_error":
                self._room_error.set()
            elif t == "countdown":
                self.countdown = msg.get("seconds")
            else:
                self.recv_queue.put(msg)
