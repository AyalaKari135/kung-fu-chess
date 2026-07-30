"""
login_window.py — Tkinter UI for login, matchmaking, and room selection.
"""
from __future__ import annotations
import tkinter as tk

BG        = "#0f0f1a"
BG2       = "#1a1a2e"
FG        = "#e0e0f0"
FG_DIM    = "#7a7a9a"
ACCENT    = "#7c6af7"
ACCENT2   = "#a78bfa"
BTN_BG    = "#1e1e35"
BTN_HOV   = "#2a2a4a"
ERR       = "#f87171"
OK        = "#4ade80"
GOLD      = "#fbbf24"
BORDER    = "#2e2e50"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_SUB   = ("Segoe UI", 9)
FONT_LG    = ("Segoe UI", 13, "bold")
FONT       = ("Segoe UI", 11)
FONT_SM    = ("Segoe UI", 9)


def _entry(parent, show=None, width=22):
    e = tk.Entry(parent, bg=BTN_BG, fg=FG, insertbackground=ACCENT2,
                 relief="flat", font=FONT, show=show, width=width,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT)
    return e


def _btn(parent, text, cmd, width=22, bg=BTN_BG, fg=FG, font=FONT):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg=fg, activebackground=BTN_HOV,
                  activeforeground=ACCENT2, relief="flat", font=font,
                  width=width, cursor="hand2",
                  highlightthickness=1, highlightbackground=BORDER)
    return b


def _label(parent, text, fg=FG, font=FONT, bg=BG):
    return tk.Label(parent, text=text, bg=bg, fg=fg, font=font)


def _divider(parent):
    f = tk.Frame(parent, bg=BORDER, height=1)
    f.pack(fill="x", padx=24, pady=6)


class LoginWindow:
    """
    result        — (username, password) after login, or None if closed
    _room_action  — None | "create" | "join"
    _room_id_input — room id string when joining
    """

    def __init__(self) -> None:
        self._root: tk.Tk | None = None
        self.result: tuple[str, str] | None = None
        self._room_action: str | None = None
        self._room_id_input: str = ""
        self._status: tk.Label | None = None
        self._play_btn: tk.Button | None = None
        self._status2: tk.Label | None = None

    # ── Screen 1: Login ──────────────────────────────────────────────

    def _show_login_screen(self) -> None:
        self._clear()
        root = self._root
        root.configure(bg=BG)

        # ── header ──
        header = tk.Frame(root, bg=ACCENT, height=4)
        header.pack(fill="x")

        tk.Frame(root, bg=BG, height=10).pack()

        # ── logo area ──
        logo_frame = tk.Frame(root, bg=BG)
        logo_frame.pack(pady=(10, 0))
        _label(logo_frame, "♟", fg=ACCENT2, font=("Segoe UI", 28), bg=BG).pack()
        _label(logo_frame, "KUNGFU CHESS", fg=ACCENT2, font=FONT_TITLE, bg=BG).pack()
        _label(logo_frame, "Real-time chess. No turns.", fg=FG_DIM, font=FONT_SUB, bg=BG).pack(pady=(2, 0))

        tk.Frame(root, bg=BG, height=6).pack()
        _divider(root)

        # ── form ──
        form = tk.Frame(root, bg=BG)
        form.pack(padx=30, fill="x")

        _label(form, "Username", fg=FG_DIM, font=FONT_SM, bg=BG).pack(anchor="w", pady=(8, 2))
        user_e = _entry(form)
        user_e.pack(fill="x", ipady=6)

        _label(form, "Password", fg=FG_DIM, font=FONT_SM, bg=BG).pack(anchor="w", pady=(10, 2))
        pass_e = _entry(form, show="•")
        pass_e.pack(fill="x", ipady=6)

        status = _label(form, "", fg=ERR, font=FONT_SM, bg=BG)
        status.pack(pady=(6, 0))
        self._status = status

        def _submit():
            u = user_e.get().strip()
            p = pass_e.get().strip()
            if not u or not p:
                status.config(text="⚠  Please fill in both fields.")
                return
            self.result = (u, p)
            root.destroy()

        tk.Frame(root, bg=BG, height=4).pack()
        btn = _btn(form, "Login / Register", _submit, bg=ACCENT, fg="white", font=FONT_LG)
        btn.pack(fill="x", ipady=8, pady=(4, 0))

        # ── footer ──
        tk.Frame(root, bg=BG, height=8).pack()
        _label(root, "New user? Just register with any password.", fg=FG_DIM, font=FONT_SUB, bg=BG).pack()
        tk.Frame(root, bg=BG, height=6).pack()

        root.bind("<Return>", lambda _: _submit())
        user_e.focus_set()

    # ── Screen 2: Play / Room ────────────────────────────────────────

    def show_play_screen(self, username: str, rating: int, registered: bool) -> None:
        self._clear()
        root = self._root
        root.configure(bg=BG)

        # ── header bar ──
        header = tk.Frame(root, bg=ACCENT, height=4)
        header.pack(fill="x")

        tk.Frame(root, bg=BG, height=8).pack()

        # ── user info ──
        info = tk.Frame(root, bg=BG2, bd=0, relief="flat",
                        highlightthickness=1, highlightbackground=BORDER)
        info.pack(fill="x", padx=20, pady=(8, 4))

        inner = tk.Frame(info, bg=BG2)
        inner.pack(padx=14, pady=10)

        _label(inner, f"♟  {username}", fg=ACCENT2, font=FONT_LG, bg=BG2).pack(anchor="w")
        tag = "✓ registered" if registered else "new player"
        _label(inner, f"ELO  {rating}   •   {tag}", fg=GOLD, font=FONT_SM, bg=BG2).pack(anchor="w", pady=(2, 0))

        _divider(root)

        # ── play button ──
        play_frame = tk.Frame(root, bg=BG)
        play_frame.pack(padx=20, fill="x")

        self._play_btn = _btn(play_frame, "▶   Play  (matchmaking)", lambda: None,
                              bg=ACCENT, fg="white", font=FONT_LG)
        self._play_btn.pack(fill="x", ipady=8)

        _label(root, "── or private room ──", fg=FG_DIM, font=FONT_SUB, bg=BG).pack(pady=8)

        # ── room buttons ──
        room_frame = tk.Frame(root, bg=BG)
        room_frame.pack(padx=20, fill="x")

        _btn(room_frame, "＋  Create private room", self._on_create,
             bg=BTN_BG, fg=ACCENT2).pack(fill="x", ipady=6, pady=(0, 6))

        join_row = tk.Frame(room_frame, bg=BG)
        join_row.pack(fill="x")

        self._room_id_var = tk.StringVar()
        room_e = tk.Entry(join_row, textvariable=self._room_id_var,
                          bg=BTN_BG, fg=FG, insertbackground=ACCENT2,
                          relief="flat", font=FONT, width=10,
                          highlightthickness=1, highlightbackground=BORDER,
                          highlightcolor=ACCENT)
        room_e.pack(side="left", ipady=6, fill="x", expand=True)
        room_e.insert(0, "Room ID")
        room_e.config(fg=FG_DIM)

        def _clear_placeholder(e):
            if room_e.get() == "Room ID":
                room_e.delete(0, "end")
                room_e.config(fg=FG)

        def _restore_placeholder(e):
            if not room_e.get().strip():
                room_e.insert(0, "Room ID")
                room_e.config(fg=FG_DIM)

        room_e.bind("<FocusIn>", _clear_placeholder)
        room_e.bind("<FocusOut>", _restore_placeholder)

        _btn(join_row, "Join", self._on_join, width=8,
             bg=BTN_HOV, fg=ACCENT2).pack(side="left", padx=(6, 0), ipady=6)

        # ── status ──
        self._status2 = _label(root, "", fg=FG_DIM, font=FONT_SM, bg=BG)
        self._status2.pack(pady=(8, 4))

    def _on_create(self) -> None:
        self._room_action = "create"
        if self._status2:
            self._status2.config(text="Creating room...", fg=FG_DIM)
        if callable(getattr(self, 'on_create_cb', None)):
            self.on_create_cb()

    def _on_join(self) -> None:
        rid = self._room_id_var.get().strip()
        if not rid or rid == "Room ID":
            if self._status2:
                self._status2.config(text="⚠  Enter a room ID.", fg=ERR)
            return
        self._room_action = "join"
        self._room_id_input = rid
        if self._status2:
            self._status2.config(text=f"Joining room {rid}...", fg=FG_DIM)
        if callable(getattr(self, 'on_join_cb', None)):
            self.on_join_cb(rid)

    # ── helpers ──────────────────────────────────────────────────────

    def _clear(self) -> None:
        for w in self._root.winfo_children():
            w.destroy()
