"""
Ludo Game (Tkinter GUI)
-----------------------
A complete, zero-dependency Ludo game supporting 2-4 players
with any mix of Human and Computer (AI) players.

Run:
    python ludo.py
"""

from __future__ import annotations

import io
import math
import random
import struct
import tkinter as tk
import wave
from dataclasses import dataclass, field
from tkinter import messagebox
from typing import Dict, List, Optional, Set, Tuple

try:
    import winsound as _winsound
except ImportError:  # pragma: no cover - non-Windows fallback
    _winsound = None  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# Board Geometry & Constants (Standard 15x15 Ludo Grid)
# ---------------------------------------------------------------------------

GRID_SIZE = 15
MAIN_PATH_LEN = 52
HOME_STRETCH_LEN = 5
FINISH_PROGRESS = 56  # -1 = yard, 0..50 = main track, 51..55 = home col, 56 = home
MAX_CONSECUTIVE_SIXES = 3

# Outer 52-tile clockwise loop starting at Red's entry tile (6, 1)
MAIN_PATH: List[Tuple[int, int]] = [
    # Left arm, top row -> going right (0..4)
    (6, 1), (6, 2), (6, 3), (6, 4), (6, 5),
    # Top arm, left col -> going up (5..10)
    (5, 6), (4, 6), (3, 6), (2, 6), (1, 6), (0, 6),
    # Top edge -> going right (11..12)
    (0, 7), (0, 8),
    # Top arm, right col -> going down (13..17)  [13 = Green start]
    (1, 8), (2, 8), (3, 8), (4, 8), (5, 8),
    # Right arm, top row -> going right (18..23)
    (6, 9), (6, 10), (6, 11), (6, 12), (6, 13), (6, 14),
    # Right edge -> going down (24..25)
    (7, 14), (8, 14),
    # Right arm, bottom row -> going left (26..30)  [26 = Yellow start]
    (8, 13), (8, 12), (8, 11), (8, 10), (8, 9),
    # Bottom arm, right col -> going down (31..36)
    (9, 8), (10, 8), (11, 8), (12, 8), (13, 8), (14, 8),
    # Bottom edge -> going left (37..38)
    (14, 7), (14, 6),
    # Bottom arm, left col -> going up (39..43)  [39 = Blue start]
    (13, 6), (12, 6), (11, 6), (10, 6), (9, 6),
    # Left arm, bottom row -> going left (44..49)
    (8, 5), (8, 4), (8, 3), (8, 2), (8, 1), (8, 0),
    # Left edge -> going up (50..51)
    (7, 0), (6, 0),
]

PLAYER_ORDER = ["Red", "Green", "Yellow", "Blue"]

PLAYER_CONFIG: Dict[str, Dict[str, object]] = {
    "Red": {
        "color": "#DC2626",
        "dark": "#991B1B",
        "light": "#FEE2E2",
        "mid": "#F87171",
        "yard_origin": (0, 0),
        "yard_slots": [(1.5, 1.5), (1.5, 3.5), (3.5, 1.5), (3.5, 3.5)],
        "start_index": 0,
        "home_path": [(7, 1), (7, 2), (7, 3), (7, 4), (7, 5)],
        "finish_slot": (7.0, 6.45),
        "arrow_dir": "right",
        "triangle": [(6, 6), (6, 9), (7.5, 7.5)],
    },
    "Green": {
        "color": "#16A34A",
        "dark": "#166534",
        "light": "#DCFCE7",
        "mid": "#4ADE80",
        "yard_origin": (0, 9),
        "yard_slots": [(1.5, 10.5), (1.5, 12.5), (3.5, 10.5), (3.5, 12.5)],
        "start_index": 13,
        "home_path": [(1, 7), (2, 7), (3, 7), (4, 7), (5, 7)],
        "finish_slot": (6.45, 7.0),
        "arrow_dir": "down",
        "triangle": [(6, 6), (9, 6), (7.5, 7.5)],
    },
    "Yellow": {
        "color": "#EAB308",
        "dark": "#A16207",
        "light": "#FEF9C3",
        "mid": "#FACC15",
        "yard_origin": (9, 9),
        "yard_slots": [(10.5, 10.5), (10.5, 12.5), (12.5, 10.5), (12.5, 12.5)],
        "start_index": 26,
        "home_path": [(7, 13), (7, 12), (7, 11), (7, 10), (7, 9)],
        "finish_slot": (7.0, 7.55),
        "arrow_dir": "left",
        "triangle": [(9, 6), (9, 9), (7.5, 7.5)],
    },
    "Blue": {
        "color": "#2563EB",
        "dark": "#1E40AF",
        "light": "#DBEAFE",
        "mid": "#60A5FA",
        "yard_origin": (9, 0),
        "yard_slots": [(10.5, 1.5), (10.5, 3.5), (12.5, 1.5), (12.5, 3.5)],
        "start_index": 39,
        "home_path": [(13, 7), (12, 7), (11, 7), (10, 7), (9, 7)],
        "finish_slot": (7.55, 7.0),
        "arrow_dir": "up",
        "triangle": [(6, 9), (9, 9), (7.5, 7.5)],
    },
}

# Wait: fix triangle vertices to match screen coordinates (row = y, col = x)
# Using (x=col, y=row) for center home triangles:
PLAYER_CONFIG["Red"]["triangle_xy"] = [(6, 6), (6, 9), (7.5, 7.5)]      # left
PLAYER_CONFIG["Green"]["triangle_xy"] = [(6, 6), (9, 6), (7.5, 7.5)]    # top
PLAYER_CONFIG["Yellow"]["triangle_xy"] = [(9, 6), (9, 9), (7.5, 7.5)]   # right
PLAYER_CONFIG["Blue"]["triangle_xy"] = [(6, 9), (9, 9), (7.5, 7.5)]     # bottom

# Finish token cluster anchors in (row, col) inside each color's triangle
FINISH_OFFSETS: List[Tuple[float, float]] = [
    (-0.20, -0.20), (-0.20, 0.20), (0.20, -0.20), (0.20, 0.20)
]
PLAYER_CONFIG["Red"]["finish_center"] = (7.5, 6.55)
PLAYER_CONFIG["Green"]["finish_center"] = (6.55, 7.5)
PLAYER_CONFIG["Yellow"]["finish_center"] = (7.5, 8.45)
PLAYER_CONFIG["Blue"]["finish_center"] = (8.45, 7.5)

# Safe squares: all 4 start tiles + 4 star tiles
START_INDICES: Set[int] = {0, 13, 26, 39}
STAR_INDICES: Set[int] = {8, 21, 34, 47}
SAFE_INDICES: Set[int] = START_INDICES | STAR_INDICES

# Dice pip positions normalized in [0..1]
DICE_PIPS: Dict[int, List[Tuple[float, float]]] = {
    1: [(0.5, 0.5)],
    2: [(0.26, 0.26), (0.74, 0.74)],
    3: [(0.26, 0.26), (0.5, 0.5), (0.74, 0.74)],
    4: [(0.26, 0.26), (0.74, 0.26), (0.26, 0.74), (0.74, 0.74)],
    5: [(0.26, 0.26), (0.74, 0.26), (0.5, 0.5), (0.26, 0.74), (0.74, 0.74)],
    6: [(0.26, 0.22), (0.74, 0.22), (0.26, 0.5), (0.74, 0.5), (0.26, 0.78), (0.74, 0.78)],
}

# Theme palette
BG_APP = "#0F172A"
BG_PANEL = "#1E293B"
BG_CARD = "#334155"
BOARD_BG = "#FFFDF7"
BOARD_LINE = "#CBD5E1"
BOARD_OUTER = "#334155"
TEXT_LIGHT = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
ACCENT_GOLD = "#FBBF24"


# ---------------------------------------------------------------------------
# Pure Game State & Rules
# ---------------------------------------------------------------------------

@dataclass
class Token:
    color: str
    token_id: int  # 0..3
    progress: int = -1  # -1=yard, 0..50=main path, 51..55=home col, 56=finished

    @property
    def in_yard(self) -> bool:
        return self.progress == -1

    @property
    def is_finished(self) -> bool:
        return self.progress == FINISH_PROGRESS

    @property
    def on_main_path(self) -> bool:
        return 0 <= self.progress <= 50

    def main_path_index(self) -> Optional[int]:
        if not self.on_main_path:
            return None
        start = int(PLAYER_CONFIG[self.color]["start_index"])
        return (start + self.progress) % MAIN_PATH_LEN

    def grid_coord(self) -> Tuple[float, float]:
        cfg = PLAYER_CONFIG[self.color]
        if self.in_yard:
            slots = cfg["yard_slots"]
            r, c = slots[self.token_id]
            return (float(r) + 0.5, float(c) + 0.5)
        if self.on_main_path:
            idx = self.main_path_index()
            assert idx is not None
            r, c = MAIN_PATH[idx]
            return (float(r) + 0.5, float(c) + 0.5)
        if 51 <= self.progress <= 55:
            home_path = cfg["home_path"]
            r, c = home_path[self.progress - 51]
            return (float(r) + 0.5, float(c) + 0.5)
        # Finished inside color's center triangle
        cr, cc = cfg["finish_center"]
        dr, dc = FINISH_OFFSETS[self.token_id]
        return (cr + dr, cc + dc)


@dataclass
class PlayerState:
    color: str
    role: str  # "Human", "CPU", or "Off"
    tokens: List[Token] = field(default_factory=list)
    rank: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.tokens:
            self.tokens = [Token(self.color, i) for i in range(4)]

    @property
    def active(self) -> bool:
        return self.role != "Off"

    @property
    def finished_count(self) -> int:
        return sum(1 for t in self.tokens if t.is_finished)

    @property
    def has_won(self) -> bool:
        return self.finished_count == 4


class LudoEngine:
    """Encapsulates all Ludo rules, turn order, captures, and AI decisions."""

    def __init__(self, roles: Dict[str, str], seed: Optional[int] = None) -> None:
        self.rng = random.Random(seed)
        self.players: Dict[str, PlayerState] = {
            c: PlayerState(c, roles.get(c, "Off")) for c in PLAYER_ORDER
        }
        self.active_order: List[str] = [c for c in PLAYER_ORDER if self.players[c].active]
        if len(self.active_order) < 2:
            raise ValueError("At least 2 active players are required.")
        self.turn_idx: int = 0
        self.dice_value: Optional[int] = None
        self.consecutive_sixes: int = 0
        self.finished_order: List[str] = []
        self.phase: str = "ROLL"  # "ROLL", "MOVE", "GAME_OVER"
        self.last_message: str = f"{self.current_color}'s turn — roll the dice!"

    @property
    def current_color(self) -> str:
        return self.active_order[self.turn_idx]

    @property
    def current_player(self) -> PlayerState:
        return self.players[self.current_color]

    def unfinished_players(self) -> List[str]:
        return [c for c in self.active_order if not self.players[c].has_won]

    def target_progress(self, token: Token, roll: int) -> Optional[int]:
        if token.is_finished:
            return None
        if token.in_yard:
            return 0 if roll == 6 else None
        nxt = token.progress + roll
        if nxt > FINISH_PROGRESS:
            return None
        return nxt

    def valid_moves(self, color: Optional[str] = None, roll: Optional[int] = None) -> List[Token]:
        c = color or self.current_color
        r = self.dice_value if roll is None else roll
        if r is None:
            return []
        return [t for t in self.players[c].tokens if self.target_progress(t, r) is not None]

    def roll_dice(self, forced_value: Optional[int] = None) -> Tuple[int, str, List[Token]]:
        """Roll the die and return (value, outcome, valid_tokens).

        outcome is one of:
          - "MOVE"       : player has at least one legal move
          - "NO_MOVES"   : no legal move; turn passed
          - "THREE_SIXES": rolled three 6s in a row; turn passed
        """
        if self.phase != "ROLL":
            raise RuntimeError(f"Cannot roll during phase {self.phase}")

        roll = forced_value if forced_value is not None else self.rng.randint(1, 6)
        self.dice_value = roll

        if roll == 6:
            self.consecutive_sixes += 1
            if self.consecutive_sixes >= MAX_CONSECUTIVE_SIXES:
                c = self.current_color
                self.consecutive_sixes = 0
                self.last_message = f"{c} rolled three 6s! Turn forfeited."
                self._advance_turn()
                return roll, "THREE_SIXES", []
        else:
            self.consecutive_sixes = 0

        moves = self.valid_moves(self.current_color, roll)
        if not moves:
            c = self.current_color
            self.last_message = f"{c} rolled {roll} — no moves available."
            if roll == 6:
                # Normally shouldn't happen unless all remaining tokens are near home
                # needing < 6; keeping rule fair: forfeit turn when no move exists.
                self.consecutive_sixes = 0
            self._advance_turn()
            return roll, "NO_MOVES", []

        self.phase = "MOVE"
        self.last_message = f"{self.current_color} rolled {roll} — choose a token."
        return roll, "MOVE", moves

    def preview_captures(self, token: Token, target: int) -> List[Token]:
        """Return opponent tokens that would be captured if `token` lands on `target`."""
        if not (0 <= target <= 50):
            return []
        start = int(PLAYER_CONFIG[token.color]["start_index"])
        dest_idx = (start + target) % MAIN_PATH_LEN
        if dest_idx in SAFE_INDICES:
            return []
        captured: List[Token] = []
        for opp_color in self.active_order:
            if opp_color == token.color:
                continue
            for opp_tok in self.players[opp_color].tokens:
                if opp_tok.on_main_path and opp_tok.main_path_index() == dest_idx:
                    captured.append(opp_tok)
        return captured

    @staticmethod
    def return_path_steps(progress: int) -> List[int]:
        """Return progress steps tracing backward from `progress` to the yard (-1)."""
        if progress <= 0:
            return [-1]
        return list(range(progress - 1, -1, -1)) + [-1]

    def path_steps_for_move(self, token: Token, roll: int) -> List[int]:
        """Return the sequence of progress values the token steps through."""
        target = self.target_progress(token, roll)
        if target is None:
            return []
        if token.in_yard:
            return [0]
        return list(range(token.progress + 1, target + 1))

    def apply_move(self, token: Token) -> Dict[str, object]:
        """Execute moving `token` by `self.dice_value`.

        Returns a summary dict with keys:
          color, token_id, roll, old_progress, new_progress,
          captured (list of Token), captured_from (list of (Token, old_progress)),
          finished_token (bool), player_won (bool), bonus_turn (bool),
          game_over (bool), message (str)
        """
        if self.phase != "MOVE" or self.dice_value is None:
            raise RuntimeError("No roll ready to move.")
        roll = self.dice_value
        target = self.target_progress(token, roll)
        if target is None or token.color != self.current_color:
            raise ValueError("Invalid token move.")

        old_progress = token.progress
        token.progress = target
        captured: List[Token] = []
        captured_from: List[Tuple[Token, int]] = []
        finished_token = (target == FINISH_PROGRESS)
        player_won = False
        bonus_turn = False
        game_over = False

        # Check capture on non-safe main-path tile
        if token.on_main_path:
            for opp_tok in self.preview_captures(token, target):
                captured_from.append((opp_tok, opp_tok.progress))
                opp_tok.progress = -1
                captured.append(opp_tok)

        player = self.players[token.color]
        if finished_token and player.has_won and player.rank is None:
            player_won = True
            self.finished_order.append(token.color)
            player.rank = len(self.finished_order)

        # Determine game over (only 1 unfinished player left)
        remaining = self.unfinished_players()
        if len(remaining) <= 1:
            for last_c in remaining:
                self.finished_order.append(last_c)
                self.players[last_c].rank = len(self.finished_order)
            self.phase = "GAME_OVER"
            game_over = True
            winner = self.finished_order[0]
            msg = f"{winner} wins the game!"
        else:
            # Build event message
            parts = []
            if old_progress == -1:
                parts.append(f"{token.color} entered play!")
            elif finished_token:
                parts.append(f"{token.color} got a token Home!")
            if captured:
                names = ", ".join(sorted({t.color for t in captured}))
                parts.append(f"Captured {names}!")
            if player_won:
                parts.append(f"{token.color} finished {_ordinal(player.rank)}!")

            # Bonus turn if rolled 6, captured, or got a token home (and hasn't finished all 4)
            if not player_won and (roll == 6 or captured or finished_token):
                bonus_turn = True
                self.phase = "ROLL"
                self.dice_value = None
                if not parts:
                    parts.append(f"{token.color} rolled 6 — bonus turn!")
                else:
                    parts.append("Roll again!")
            else:
                self.consecutive_sixes = 0
                self._advance_turn()
                if not parts:
                    parts.append(f"{token.color} moved {roll}.")
                parts.append(f"{self.current_color}'s turn.")
            msg = " ".join(parts)

        self.last_message = msg
        return {
            "color": token.color,
            "token_id": token.token_id,
            "roll": roll,
            "old_progress": old_progress,
            "new_progress": target,
            "captured": captured,
            "captured_from": captured_from,
            "finished_token": finished_token,
            "player_won": player_won,
            "bonus_turn": bonus_turn,
            "game_over": game_over,
            "message": msg,
        }

    def _advance_turn(self) -> None:
        self.dice_value = None
        if len(self.unfinished_players()) == 0:
            self.phase = "GAME_OVER"
            return
        for _ in range(len(self.active_order)):
            self.turn_idx = (self.turn_idx + 1) % len(self.active_order)
            if not self.players[self.current_color].has_won:
                break
        self.phase = "ROLL"

    # -- AI Heuristic -------------------------------------------------------

    def _is_index_threatened(self, color: str, path_idx: int) -> bool:
        """True if an opponent token sits 1..6 tiles behind `path_idx`."""
        if path_idx in SAFE_INDICES:
            return False
        for opp_color in self.active_order:
            if opp_color == color:
                continue
            for opp_tok in self.players[opp_color].tokens:
                if not opp_tok.on_main_path:
                    continue
                opp_idx = opp_tok.main_path_index()
                if opp_idx is None:
                    continue
                dist = (path_idx - opp_idx) % MAIN_PATH_LEN
                if 1 <= dist <= 6:
                    return True
        return False

    def choose_ai_token(self, valid: List[Token], roll: int) -> Token:
        """Pick the highest-scoring legal move for a CPU player."""
        best_token = valid[0]
        best_score = -10_000.0
        for tok in valid:
            target = self.target_progress(tok, roll)
            if target is None:
                continue
            score = 0.0
            start = int(PLAYER_CONFIG[tok.color]["start_index"])

            # 1. Exact finish into Home
            if target == FINISH_PROGRESS:
                score += 1000.0

            # 2. Capture opponent token(s)
            if 0 <= target <= 50:
                dest_idx = (start + target) % MAIN_PATH_LEN
                if dest_idx not in SAFE_INDICES:
                    captures = 0
                    for opp_c in self.active_order:
                        if opp_c == tok.color:
                            continue
                        for opp_tok in self.players[opp_c].tokens:
                            if opp_tok.on_main_path and opp_tok.main_path_index() == dest_idx:
                                captures += 1
                    score += captures * 650.0
                # 3. Bonus for landing on safe square
                if dest_idx in SAFE_INDICES:
                    score += 140.0
                # 4. Penalize landing in danger
                if self._is_index_threatened(tok.color, dest_idx):
                    score -= 180.0

            # 5. Leaving the yard on a 6 is strongly favored
            if tok.in_yard and target == 0:
                score += 360.0

            # 6. Escaping danger if currently threatened
            if tok.on_main_path:
                cur_idx = tok.main_path_index()
                if cur_idx is not None and self._is_index_threatened(tok.color, cur_idx):
                    score += 220.0

            # 7. Entering safe home column
            if tok.on_main_path and 51 <= target <= 55:
                score += 260.0

            # 8. Prefer advancing tokens further along (and slight tie-break jitter)
            score += target * 2.5 + self.rng.uniform(0.0, 1.5)

            if score > best_score:
                best_score = score
                best_token = tok
        return best_token


def _ordinal(n: Optional[int]) -> str:
    if n is None:
        return ""
    if 10 <= (n % 100) <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


# ---------------------------------------------------------------------------
# Zero-Dependency Synthesized Sound Effects (Windows winsound + in-memory WAV)
# ---------------------------------------------------------------------------

class SoundFX:
    """Synthesizes crisp game sound effects in memory without external files."""

    SAMPLE_RATE = 22050

    def __init__(self, enabled_var: Optional[tk.BooleanVar] = None) -> None:
        self.enabled_var = enabled_var
        self._rng = random.Random(42)
        self.sounds: Dict[str, bytes] = {}
        self._build_all()

    @property
    def enabled(self) -> bool:
        if _winsound is None:
            return False
        if self.enabled_var is None:
            return True
        return bool(self.enabled_var.get())

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        data = self.sounds.get(name)
        if not data or _winsound is None:
            return
        try:
            _winsound.PlaySound(
                data,
                _winsound.SND_MEMORY | _winsound.SND_ASYNC | _winsound.SND_NODEFAULT,
          )
        except RuntimeError:
            pass

    @classmethod
    def _encode_wav(cls, samples: List[float]) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(cls.SAMPLE_RATE)
            frames = bytearray()
            for s in samples:
                clamped = max(-1.0, min(1.0, s))
                frames.extend(struct.pack("<h", int(clamped * 30000)))
            wf.writeframes(bytes(frames))
        return buf.getvalue()

    def _add_tone(
        self,
        buf: List[float],
        start_s: float,
        dur_s: float,
        freq_start: float,
        freq_end: float,
        amp: float = 0.4,
        decay: float = 6.0,
        harmonic: float = 0.0,
    ) -> None:
        sr = self.SAMPLE_RATE
        i0 = int(start_s * sr)
        n = int(dur_s * sr)
        phase = 0.0
        for i in range(n):
            idx = i0 + i
            if idx >= len(buf):
                break
            t = i / sr
            u = i / max(1, n - 1)
            freq = freq_start + (freq_end - freq_start) * u
            phase += 2.0 * math.pi * freq / sr
            env = math.exp(-decay * u) * min(1.0, i / max(1, int(0.004 * sr)))
            val = math.sin(phase) + harmonic * math.sin(2.0 * phase)
            buf[idx] += amp * env * val

    def _add_noise_burst(
        self,
        buf: List[float],
        start_s: float,
        dur_s: float,
        amp: float = 0.4,
        decay: float = 9.0,
        smooth: int = 1,
    ) -> None:
        sr = self.SAMPLE_RATE
        i0 = int(start_s * sr)
        n = int(dur_s * sr)
        prev = 0.0
        alpha = 1.0 / max(1, smooth)
        for i in range(n):
            idx = i0 + i
            if idx >= len(buf):
                break
            u = i / max(1, n - 1)
            raw = self._rng.uniform(-1.0, 1.0)
            prev = prev * (1.0 - alpha) + raw * alpha
            env = math.exp(-decay * u) * min(1.0, i / max(1, int(0.002 * sr)))
            buf[idx] += amp * env * prev

    def _add_cracker(self, buf: List[float], start_s: float, gain: float = 1.0) -> None:
        # Deep muffled firework boom
        self._add_tone(buf, start_s, 0.28, 125.0, 38.0, amp=0.42 * gain, decay=6.5)
        self._add_noise_burst(buf, start_s, 0.24, amp=0.48 * gain, decay=8.5, smooth=4)
        # Rapid sparkling crackle pops right after boom
        for k in range(12):
            off = start_s + 0.05 + k * 0.028 + self._rng.uniform(0.0, 0.018)
            pop_amp = self._rng.uniform(0.18, 0.34) * gain
            self._add_noise_burst(buf, off, 0.032, amp=pop_amp, decay=18.0, smooth=1)
            self._add_tone(buf, off, 0.02, self._rng.uniform(1400, 2600), 600,
                           amp=0.10 * gain, decay=22.0)

    def _build_all(self) -> None:
        sr = self.SAMPLE_RATE

        # 1. Dice roll wooden rattle / clatter
        dice_buf = [0.0] * int(0.56 * sr)
        tap_times = [0.00, 0.055, 0.115, 0.185, 0.265, 0.355, 0.455]
        for idx, t0 in enumerate(tap_times):
            pitch = 310 + (idx % 3) * 85 + self._rng.uniform(-25, 25)
            amp = 0.34 * (0.95 - idx * 0.06)
            self._add_tone(dice_buf, t0, 0.05, pitch, pitch * 0.58, amp=amp, decay=14.0)
            self._add_noise_burst(dice_buf, t0, 0.035, amp=amp * 0.9, decay=16.0, smooth=2)
        self.sounds["dice_roll"] = self._encode_wav(dice_buf)

        # 2. Rolling a 6 bright chime
        six_buf = [0.0] * int(0.42 * sr)
        for i, freq in enumerate((523.25, 659.25, 783.99, 1046.50)):
            self._add_tone(six_buf, i * 0.055, 0.24, freq, freq, amp=0.28, decay=5.5, harmonic=0.18)
        self.sounds["dice_six"] = self._encode_wav(six_buf)

        # 3. Token step soft wooden tock
        step_buf = [0.0] * int(0.075 * sr)
        self._add_tone(step_buf, 0.0, 0.065, 560.0, 290.0, amp=0.38, decay=15.0)
        self._add_noise_burst(step_buf, 0.0, 0.02, amp=0.22, decay=22.0, smooth=2)
        self.sounds["step"] = self._encode_wav(step_buf)

        # 4. Capture ("eating") punchy impact pop
        cap_buf = [0.0] * int(0.36 * sr)
        self._add_tone(cap_buf, 0.0, 0.14, 340.0, 110.0, amp=0.52, decay=7.5, harmonic=0.25)
        self._add_noise_burst(cap_buf, 0.0, 0.09, amp=0.40, decay=12.0, smooth=2)
        self._add_tone(cap_buf, 0.11, 0.22, 620.0, 190.0, amp=0.30, decay=7.0)
        self.sounds["capture"] = self._encode_wav(cap_buf)

        # 5. Token reaching Home warm arpeggio
        home_buf = [0.0] * int(0.44 * sr)
        for i, freq in enumerate((392.0, 493.88, 587.33, 783.99)):
            self._add_tone(home_buf, i * 0.065, 0.26, freq, freq, amp=0.30, decay=5.0, harmonic=0.15)
        self.sounds["home"] = self._encode_wav(home_buf)

        # 6. Single firework cracker burst pop
        pop_buf = [0.0] * int(0.55 * sr)
        self._add_cracker(pop_buf, 0.0, gain=0.95)
        self.sounds["cracker_pop"] = self._encode_wav(pop_buf)

        # 7. Grand Win Fanfare + layered bursting firecrackers
        win_buf = [0.0] * int(2.6 * sr)
        fanfare = [
            (0.00, 0.14, 523.25),   # C5
            (0.14, 0.14, 659.25),   # E5
            (0.28, 0.14, 783.99),   # G5
            (0.42, 0.42, 1046.50),  # C6
            (0.86, 0.16, 783.99),   # G5
            (1.02, 0.65, 1046.50),  # C6 hold
        ]
        for t0, dur, freq in fanfare:
            self._add_tone(win_buf, t0, dur + 0.12, freq, freq, amp=0.22, decay=3.6, harmonic=0.22)
        # Warm backing harmony chord on final note
        for freq in (523.25, 659.25, 783.99):
            self._add_tone(win_buf, 1.02, 0.85, freq, freq, amp=0.12, decay=3.2)
        # Firecracker bursts synchronized across the victory celebration
        self._add_cracker(win_buf, 0.08, gain=0.72)
        self._add_cracker(win_buf, 0.52, gain=0.80)
        self._add_cracker(win_buf, 1.05, gain=0.85)
        self._add_cracker(win_buf, 1.55, gain=0.75)
        self._add_cracker(win_buf, 1.98, gain=0.68)
        self.sounds["win_crackers"] = self._encode_wav(win_buf)


# ---------------------------------------------------------------------------
# Tkinter GUI Application
# ---------------------------------------------------------------------------

class LudoApp:
    BOARD_PX = 630  # 15 * 42px
    CELL_PX = BOARD_PX // GRID_SIZE
    MARGIN_PX = 16
    CANVAS_PX = BOARD_PX + 2 * MARGIN_PX

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Ludo Game")
        self.root.configure(bg=BG_APP)
        self.root.resizable(False, False)

        # Player setup state
        self.role_vars: Dict[str, tk.StringVar] = {
            "Red": tk.StringVar(value="Human"),
            "Green": tk.StringVar(value="CPU"),
            "Yellow": tk.StringVar(value="CPU"),
            "Blue": tk.StringVar(value="CPU"),
        }
        self.auto_move_single = tk.BooleanVar(value=False)
        self.sound_enabled = tk.BooleanVar(value=True)
        self.sfx = SoundFX(self.sound_enabled)

        # Runtime state
        self.engine: Optional[LudoEngine] = None
        self.valid_tokens: List[Token] = []
        self.token_item_map: Dict[int, Tuple[str, int]] = {}  # canvas tag/id -> (color, tid)
        self.animating: bool = False
        self.pulse_phase: float = 0.0
        self.pulse_job: Optional[str] = None
        self.pending_job: Optional[str] = None
        self.fireworks_job: Optional[str] = None
        self.dialog_job: Optional[str] = None
        self.dice_display: int = 1
        self.log_lines: List[str] = []
        self.anim_override: Dict[Tuple[str, int], Tuple[float, float]] = {}
        self.anim_lift: Dict[Tuple[str, int], float] = {}
        self.trail_fx: List[Tuple[float, float, str, int]] = []  # (row, col, color, age)
        self.impact_fx: Optional[Tuple[float, float, str, float]] = None  # (r, c, color, progress)
        # Fireworks / burst crackers state
        self.rockets: List[Dict[str, float]] = []
        self.sparks: List[Dict[str, object]] = []
        self.cracker_flashes: List[Dict[str, object]] = []
        self.fireworks_ticks_left: int = 0
        self.fireworks_grand: bool = False
        self.win_banner_text: str = ""
        self.win_banner_color: str = ""

        # Build main container
        self.container = tk.Frame(self.root, bg=BG_APP)
        self.container.pack(fill="both", expand=True)

        self.start_frame: Optional[tk.Frame] = None
        self.game_frame: Optional[tk.Frame] = None

        self._show_start_screen()

        # Global shortcuts
        self.root.bind("<space>", self._on_space_key)
        self.root.bind("<Return>", self._on_space_key)
        self.root.bind("<r>", self._on_reset_key)
        self.root.bind("<R>", self._on_reset_key)

    # -----------------------------------------------------------------------
    # Start / Setup Screen
    # -----------------------------------------------------------------------

    def _clear_container(self) -> None:
        self._cancel_jobs()
        for child in self.container.winfo_children():
            child.destroy()

    def _cancel_jobs(self) -> None:
        for attr in ("pulse_job", "pending_job", "fireworks_job", "dialog_job"):
            job = getattr(self, attr, None)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        self.rockets = []
        self.sparks = []
        self.cracker_flashes = []
        self.fireworks_ticks_left = 0
        self.win_banner_text = ""
        self.win_banner_color = ""

    def _show_start_screen(self) -> None:
        self._clear_container()
        self.engine = None

        outer = tk.Frame(self.container, bg=BG_APP, padx=48, pady=36)
        outer.pack(fill="both", expand=True)

        # Mini decorative colored squares header
        badge_row = tk.Frame(outer, bg=BG_APP)
        badge_row.pack(pady=(6, 12))
        for c in PLAYER_ORDER:
            sq = tk.Canvas(badge_row, width=28, height=28, bg=BG_APP, highlightthickness=0)
            sq.pack(side="left", padx=6)
            sq.create_oval(3, 3, 25, 25, fill=str(PLAYER_CONFIG[c]["color"]),
                           outline="#FFFFFF", width=2)

        tk.Label(
            outer, text="LUDO", font=("Segoe UI", 40, "bold"),
            fg=TEXT_LIGHT, bg=BG_APP,
        ).pack()
        tk.Label(
            outer, text="Classic board game for 2 to 4 players",
            font=("Segoe UI", 12), fg=TEXT_MUTED, bg=BG_APP,
        ).pack(pady=(0, 26))

        card = tk.Frame(outer, bg=BG_PANEL, padx=28, pady=22,
                        highlightbackground=BG_CARD, highlightthickness=1)
        card.pack(fill="x")

        tk.Label(
            card, text="Choose Players", font=("Segoe UI", 13, "bold"),
            fg=TEXT_LIGHT, bg=BG_PANEL,
        ).pack(anchor="w", pady=(0, 12))

        for color in PLAYER_ORDER:
            cfg = PLAYER_CONFIG[color]
            row = tk.Frame(card, bg=BG_PANEL, pady=6)
            row.pack(fill="x")

            dot = tk.Canvas(row, width=20, height=20, bg=BG_PANEL, highlightthickness=0)
            dot.pack(side="left", padx=(0, 10))
            dot.create_oval(2, 2, 18, 18, fill=str(cfg["color"]), outline="#FFFFFF", width=1.5)

            tk.Label(
                row, text=color, font=("Segoe UI", 11, "bold"),
                fg=TEXT_LIGHT, bg=BG_PANEL, width=8, anchor="w",
            ).pack(side="left")

            var = self.role_vars[color]
            for opt in ("Human", "CPU", "Off"):
                rb = tk.Radiobutton(
                    row, text=opt, variable=var, value=opt,
                    indicatoron=False, width=7, pady=4,
                    font=("Segoe UI", 9, "bold"),
                    bg=BG_CARD, fg=TEXT_LIGHT,
                    selectcolor=str(cfg["color"]),
                    activebackground=str(cfg["mid"]),
                    activeforeground="#FFFFFF",
                    relief="flat", bd=0, cursor="hand2",
                )
                rb.pack(side="left", padx=4)

        # Quick presets
        preset_row = tk.Frame(card, bg=BG_PANEL)
        preset_row.pack(fill="x", pady=(16, 4))
        tk.Label(
            preset_row, text="Quick:", font=("Segoe UI", 9),
            fg=TEXT_MUTED, bg=BG_PANEL,
        ).pack(side="left", padx=(0, 8))

        def set_preset(mapping: Dict[str, str]) -> None:
            for c, role in mapping.items():
                self.role_vars[c].set(role)

        presets = [
            ("1 vs 3 CPU", {"Red": "Human", "Green": "CPU", "Yellow": "CPU", "Blue": "CPU"}),
            ("2 Players", {"Red": "Human", "Green": "Off", "Yellow": "Human", "Blue": "Off"}),
            ("4 Players", {"Red": "Human", "Green": "Human", "Yellow": "Human", "Blue": "Human"}),
            ("Watch CPU", {"Red": "CPU", "Green": "CPU", "Yellow": "CPU", "Blue": "CPU"}),
        ]
        for label, mapping in presets:
            tk.Button(
                preset_row, text=label,
                command=lambda m=mapping: set_preset(m),
                font=("Segoe UI", 8, "bold"),
                bg=BG_CARD, fg=TEXT_LIGHT,
                activebackground="#475569", activeforeground=TEXT_LIGHT,
                relief="flat", padx=8, pady=3, cursor="hand2",
            ).pack(side="left", padx=3)

        tk.Checkbutton(
            card, text="Auto-move when only 1 token can move",
            variable=self.auto_move_single,
            font=("Segoe UI", 9),
            fg=TEXT_MUTED, bg=BG_PANEL,
            activebackground=BG_PANEL, activeforeground=TEXT_LIGHT,
            selectcolor=BG_CARD,
        ).pack(anchor="w", pady=(12, 0))
        tk.Checkbutton(
            card, text="Sound effects (dice, moves, win crackers)",
            variable=self.sound_enabled,
            font=("Segoe UI", 9),
            fg=TEXT_MUTED, bg=BG_PANEL,
            activebackground=BG_PANEL, activeforeground=TEXT_LIGHT,
            selectcolor=BG_CARD,
        ).pack(anchor="w", pady=(2, 0))

        tk.Button(
            outer, text="START GAME", command=self._start_game,
            font=("Segoe UI", 13, "bold"),
            bg="#22C55E", fg="#052E16",
            activebackground="#4ADE80", activeforeground="#052E16",
            relief="flat", padx=36, pady=12, cursor="hand2",
        ).pack(pady=(24, 6))

        tk.Label(
            outer, text="Rules: Roll 6 to exit yard • Capture opponents • Safe ★ squares • 3 sixes forfeits turn",
            font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_APP,
        ).pack(pady=(6, 0))

    # -----------------------------------------------------------------------
    # Game Screen Layout
    # -----------------------------------------------------------------------

    def _start_game(self) -> None:
        roles = {c: self.role_vars[c].get() for c in PLAYER_ORDER}
        active_count = sum(1 for r in roles.values() if r != "Off")
        if active_count < 2:
            messagebox.showwarning("Not Enough Players", "Please enable at least 2 players.")
            return

        self._clear_container()
        self.engine = LudoEngine(roles)
        self.valid_tokens = []
        self.animating = False
        self.anim_override = {}
        self.anim_lift = {}
        self.trail_fx = []
        self.impact_fx = None
        self.dice_display = 1
        self.log_lines = [f"Game started with {active_count} players."]

        main = tk.Frame(self.container, bg=BG_APP, padx=16, pady=16)
        main.pack(fill="both", expand=True)

        # Left: Board Canvas
        board_wrap = tk.Frame(main, bg=BOARD_OUTER, padx=4, pady=4)
        board_wrap.pack(side="left", padx=(0, 16))

        self.canvas = tk.Canvas(
            board_wrap,
            width=self.CANVAS_PX,
            height=self.CANVAS_PX,
            bg=BOARD_BG,
            highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_board_click)

        # Right: Control Sidebar
        side = tk.Frame(main, bg=BG_PANEL, width=290, padx=18, pady=16)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        # Title + buttons row
        hdr = tk.Frame(side, bg=BG_PANEL)
        hdr.pack(fill="x", pady=(0, 12))
        tk.Label(
            hdr, text="LUDO", font=("Segoe UI", 20, "bold"),
            fg=TEXT_LIGHT, bg=BG_PANEL,
        ).pack(side="left")
        tk.Button(
            hdr, text="Setup", command=self._show_start_screen,
            font=("Segoe UI", 9, "bold"),
            bg=BG_CARD, fg=TEXT_LIGHT,
            activebackground="#475569", activeforeground=TEXT_LIGHT,
            relief="flat", padx=10, pady=4, cursor="hand2",
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            hdr, text="Restart", command=self._start_game,
            font=("Segoe UI", 9, "bold"),
            bg=BG_CARD, fg=TEXT_LIGHT,
            activebackground="#475569", activeforeground=TEXT_LIGHT,
            relief="flat", padx=10, pady=4, cursor="hand2",
        ).pack(side="right")

        # Turn Banner
        self.turn_banner = tk.Frame(side, bg=BG_CARD, padx=12, pady=10)
        self.turn_banner.pack(fill="x", pady=(0, 14))
        self.turn_dot = tk.Canvas(self.turn_banner, width=20, height=20,
                                  bg=BG_CARD, highlightthickness=0)
        self.turn_dot.pack(side="left", padx=(0, 10))
        self.turn_label = tk.Label(
            self.turn_banner, text="", font=("Segoe UI", 13, "bold"),
            fg=TEXT_LIGHT, bg=BG_CARD, anchor="w",
        )
        self.turn_label.pack(side="left", fill="x", expand=True)

        # Dice Widget
        dice_box = tk.Frame(side, bg=BG_PANEL, pady=6)
        dice_box.pack(fill="x")

        self.dice_canvas = tk.Canvas(
            dice_box, width=108, height=108, bg=BG_PANEL,
            highlightthickness=0, cursor="hand2",
        )
        self.dice_canvas.pack()
        self.dice_canvas.bind("<Button-1>", lambda _e: self._on_roll_clicked())

        self.roll_btn = tk.Button(
            dice_box, text="ROLL DICE (Space)",
            command=self._on_roll_clicked,
            font=("Segoe UI", 11, "bold"),
            bg=ACCENT_GOLD, fg="#1E293B",
            activebackground="#FCD34D", activeforeground="#1E293B",
            disabledforeground="#64748B",
            relief="flat", padx=16, pady=8, cursor="hand2",
        )
        self.roll_btn.pack(fill="x", pady=(10, 4))

        self.status_label = tk.Label(
            side, text="", font=("Segoe UI", 10),
            fg=TEXT_LIGHT, bg=BG_PANEL, wraplength=250, justify="center",
            height=2,
        )
        self.status_label.pack(fill="x", pady=(4, 12))

        # Player Cards
        tk.Label(
            side, text="PLAYERS", font=("Segoe UI", 9, "bold"),
            fg=TEXT_MUTED, bg=BG_PANEL, anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.player_cards: Dict[str, Dict[str, object]] = {}
        for color in PLAYER_ORDER:
            p = self.engine.players[color]
            card = tk.Frame(
                side, bg=BG_CARD if p.active else "#172033",
                padx=10, pady=6, highlightthickness=2,
                highlightbackground=BG_PANEL,
            )
            card.pack(fill="x", pady=3)
            dot = tk.Canvas(card, width=14, height=14,
                            bg=card["bg"], highlightthickness=0)
            dot.pack(side="left", padx=(0, 8))
            dot.create_oval(1, 1, 13, 13,
                            fill=str(PLAYER_CONFIG[color]["color"]) if p.active else "#475569",
                            outline="#FFFFFF" if p.active else "#64748B", width=1)
            role_txt = p.role if p.active else "Off"
            name_lbl = tk.Label(
                card, text=f"{color} ({role_txt})",
                font=("Segoe UI", 10, "bold" if p.active else "normal"),
                fg=TEXT_LIGHT if p.active else TEXT_MUTED,
                bg=card["bg"], anchor="w",
            )
            name_lbl.pack(side="left")
            prog_lbl = tk.Label(
                card, text="0/4" if p.active else "—",
                font=("Segoe UI", 10, "bold"),
                fg=TEXT_LIGHT if p.active else TEXT_MUTED,
                bg=card["bg"], anchor="e",
            )
            prog_lbl.pack(side="right")
            self.player_cards[color] = {
                "frame": card, "prog": prog_lbl, "name": name_lbl, "dot": dot
            }

        # Toggles (auto-move & sound)
        tk.Checkbutton(
            side, text="Auto-move single legal token",
            variable=self.auto_move_single,
            font=("Segoe UI", 9),
            fg=TEXT_MUTED, bg=BG_PANEL,
            activebackground=BG_PANEL, activeforeground=TEXT_LIGHT,
            selectcolor=BG_CARD,
        ).pack(anchor="w", pady=(8, 0))
        tk.Checkbutton(
            side, text="Sound effects",
            variable=self.sound_enabled,
            font=("Segoe UI", 9),
            fg=TEXT_MUTED, bg=BG_PANEL,
            activebackground=BG_PANEL, activeforeground=TEXT_LIGHT,
            selectcolor=BG_CARD,
        ).pack(anchor="w", pady=(0, 8))

        # Activity Log
        tk.Label(
            side, text="ACTIVITY", font=("Segoe UI", 9, "bold"),
            fg=TEXT_MUTED, bg=BG_PANEL, anchor="w",
        ).pack(fill="x", pady=(0, 4))

        log_frame = tk.Frame(side, bg="#0F172A", padx=8, pady=6)
        log_frame.pack(fill="both", expand=True)
        self.log_label = tk.Label(
            log_frame, text="", font=("Consolas", 8),
            fg="#CBD5E1", bg="#0F172A",
            justify="left", anchor="nw", wraplength=234,
        )
        self.log_label.pack(fill="both", expand=True)

        # Draw initial board & UI
        self._draw_static_board()
        self._draw_dice(self.dice_display)
        self._redraw_tokens()
        self._refresh_ui()
        self._start_pulse_loop()
        self._maybe_trigger_cpu()

    # -----------------------------------------------------------------------
    # Board Rendering
    # -----------------------------------------------------------------------

    def _cell_xy(self, row: float, col: float) -> Tuple[float, float]:
        x = self.MARGIN_PX + col * self.CELL_PX
        y = self.MARGIN_PX + row * self.CELL_PX
        return (x, y)

    def _draw_static_board(self) -> None:
        self.canvas.delete("board")
        cs = self.CELL_PX

        # Outer border frame
        x0, y0 = self._cell_xy(0, 0)
        x1, y1 = self._cell_xy(GRID_SIZE, GRID_SIZE)
        self.canvas.create_rectangle(
            x0 - 2, y0 - 2, x1 + 2, y1 + 2,
            fill=BOARD_BG, outline=BOARD_OUTER, width=3, tags="board",
        )

        # Draw all track tiles as white cells with grid borders
        for idx, (r, c) in enumerate(MAIN_PATH):
            tx, ty = self._cell_xy(r, c)
            fill = "#FFFFFF"
            # Color the start squares
            for color in PLAYER_ORDER:
                if idx == int(PLAYER_CONFIG[color]["start_index"]):
                    fill = str(PLAYER_CONFIG[color]["color"])
            self.canvas.create_rectangle(
                tx, ty, tx + cs, ty + cs,
                fill=fill, outline=BOARD_LINE, width=1, tags="board",
            )
            if idx in START_INDICES:
                self._draw_star(tx + cs / 2, ty + cs / 2, cs * 0.28,
                                fill="#FFFFFF", outline="", tag="board")
            elif idx in STAR_INDICES:
                self._draw_star(tx + cs / 2, ty + cs / 2, cs * 0.30,
                                fill="#F59E0B", outline="#B45309", tag="board")

        # Draw colored home columns + direction arrows
        for color in PLAYER_ORDER:
            cfg = PLAYER_CONFIG[color]
            col_hex = str(cfg["color"])
            for r, c in cfg["home_path"]:
                tx, ty = self._cell_xy(r, c)
                self.canvas.create_rectangle(
                    tx, ty, tx + cs, ty + cs,
                    fill=col_hex, outline="#FFFFFF", width=1, tags="board",
                )
            # Subtle white chevron on entry edge tile
            self._draw_entry_arrow(color)

        # Draw 4 home yards
        for color in PLAYER_ORDER:
            cfg = PLAYER_CONFIG[color]
            r0, c0 = cfg["yard_origin"]
            x0, y0 = self._cell_xy(r0, c0)
            x1, y1 = self._cell_xy(r0 + 6, c0 + 6)
            self.canvas.create_rectangle(
                x0, y0, x1, y1,
                fill=str(cfg["color"]), outline=str(cfg["dark"]), width=2, tags="board",
            )
            # Inner rounded-ish white square
            pad = cs * 0.92
            self.canvas.create_rectangle(
                x0 + pad, y0 + pad, x1 - pad, y1 - pad,
                fill="#FFFFFF", outline=str(cfg["dark"]), width=2, tags="board",
            )
            # 4 circular token pads inside yard
            for sr, sc in cfg["yard_slots"]:
                cx, cy = self._cell_xy(sr + 0.5, sc + 0.5)
                rad = cs * 0.56
                self.canvas.create_oval(
                    cx - rad, cy - rad, cx + rad, cy + rad,
                    fill=str(cfg["light"]), outline=str(cfg["color"]), width=2.5,
                    tags="board",
                )

        # Draw center finish triangles (6..9, 6..9)
        for color in PLAYER_ORDER:
            pts = []
            for vx, vy in PLAYER_CONFIG[color]["triangle_xy"]:
                px, py = self._cell_xy(vy, vx)
                pts.extend([px, py])
            self.canvas.create_polygon(
                pts, fill=str(PLAYER_CONFIG[color]["color"]),
                outline="#FFFFFF", width=2, tags="board",
            )
        # Center star emblem
        cx, cy = self._cell_xy(7.5, 7.5)
        self.canvas.create_oval(
            cx - 10, cy - 10, cx + 10, cy + 10,
            fill="#FFFFFF", outline=BOARD_OUTER, width=1.5, tags="board",
        )
        self._draw_star(cx, cy, 7, fill=ACCENT_GOLD, outline="#B45309", tag="board")

        # Subtle crisp grid border around center box
        bx0, by0 = self._cell_xy(6, 6)
        bx1, by1 = self._cell_xy(9, 9)
        self.canvas.create_rectangle(
            bx0, by0, bx1, by1, outline=BOARD_OUTER, width=2, tags="board",
        )

    def _draw_entry_arrow(self, color: str) -> None:
        """Draw a crisp small arrow on the outer edge pointing into the color's home column."""
        arrow_cells = {
            "Red": (7, 0, "right"),
            "Green": (0, 7, "down"),
            "Yellow": (7, 14, "left"),
            "Blue": (14, 7, "up"),
        }
        r, c, direction = arrow_cells[color]
        cs = self.CELL_PX
        tx, ty = self._cell_xy(r, c)
        cx, cy = tx + cs / 2, ty + cs / 2
        s = cs * 0.24
        col = str(PLAYER_CONFIG[color]["color"])
        if direction == "right":
            pts = [cx - s, cy - s, cx + s, cy, cx - s, cy + s]
        elif direction == "left":
            pts = [cx + s, cy - s, cx - s, cy, cx + s, cy + s]
        elif direction == "down":
            pts = [cx - s, cy - s, cx + s, cy - s, cx, cy + s]
        else:
            pts = [cx - s, cy + s, cx + s, cy + s, cx, cy - s]
        self.canvas.create_polygon(pts, fill=col, outline="", tags="board")

    def _draw_star(
        self, cx: float, cy: float, radius: float,
        fill: str, outline: str, tag: str,
    ) -> None:
        pts: List[float] = []
        inner = radius * 0.44
        for i in range(10):
            angle = math.radians(-90 + i * 36)
            r = radius if i % 2 == 0 else inner
            pts.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])
        self.canvas.create_polygon(
            pts, fill=fill, outline=outline, width=1 if outline else 0, tags=tag,
        )

    def _draw_dice(
        self,
        value: int,
        rolling: bool = False,
        angle_deg: float = 0.0,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        lift_px: float = 0.0,
        flash: float = 0.0,
    ) -> None:
        """Render a tactile 3D-style die with rotation, squash/stretch, lift shadow, and flash."""
        c = self.dice_canvas
        c.delete("all")
        cw, ch = 108.0, 108.0
        cx, cy = cw / 2.0, ch / 2.0 + 1.0
        half = 32.0
        corner_r = 11.0
        rad = math.radians(angle_deg)
        cos_a, sin_a = math.cos(rad), math.sin(rad)

        def xform(lx: float, ly: float, dx: float = 0.0, dy: float = 0.0) -> Tuple[float, float]:
            sx, sy = lx * scale_x, ly * scale_y
            rx = sx * cos_a - sy * sin_a
            ry = sx * sin_a + sy * cos_a
            return (cx + rx + dx, cy + ry + dy)

        def rounded_poly(h: float, r: float, dx: float = 0.0, dy: float = 0.0, extra: float = 0.0) -> List[float]:
            pts: List[float] = []
            hh = h + extra
            rr = min(r + extra * 0.3, hh * 0.45)
            corners = [
                (hh - rr, -hh + rr, -90, 0),
                (hh - rr, hh - rr, 0, 90),
                (-hh + rr, hh - rr, 90, 180),
                (-hh + rr, -hh + rr, 180, 270),
            ]
            for ox, oy, a0, a1 in corners:
                for step_a in (a0, a0 + 30, a0 + 60, a1):
                    ar = math.radians(step_a)
                    px, py = xform(ox + rr * math.cos(ar), oy + rr * math.sin(ar), dx, dy)
                    pts.extend([px, py])
            return pts

        # Landing glow / celebratory burst ring
        if flash > 0.01:
            glow_r = 36.0 + (1.0 - flash) * 14.0
            glow_col = "#FDE047" if value == 6 else ACCENT_GOLD
            glow_w = max(1.0, 4.5 * flash)
            c.create_oval(
                cx - glow_r, cy - lift_px - glow_r,
                cx + glow_r, cy - lift_px + glow_r,
                fill="", outline=glow_col, width=glow_w,
            )
            if value == 6:
                for i in range(8):
                    sa = math.radians(i * 45 + (1.0 - flash) * 28)
                    sr = 35.0 + (1.0 - flash) * 14.0
                    sx = cx + sr * math.cos(sa)
                    sy = cy - lift_px + sr * math.sin(sa)
                    dot_r = 2.0 + 2.6 * flash
                    c.create_oval(
                        sx - dot_r, sy - dot_r, sx + dot_r, sy + dot_r,
                        fill="#FEF08A", outline="",
                    )

        # Grounded dynamic shadow (shifts & widens as die lifts off)
        sh_spread = 1.0 + lift_px * 0.08
        sh_pts = rounded_poly(
            half * sh_spread * 0.96, corner_r,
            dx=3.0 + lift_px * 0.25, dy=7.0 + lift_px * 0.22,
        )
        c.create_polygon(
            sh_pts, fill="#0B1120" if lift_px < 6 else "#131D31",
            outline="", smooth=False,
        )

        # Slight extruded 3D side edge underneath the die body
        body_dx = 0.0
        body_dy = -lift_px
        edge_pts = rounded_poly(half, corner_r, dx=body_dx, dy=body_dy + 4.5)
        edge_color = "#CBD5E1" if not rolling else "#94A3B8"
        c.create_polygon(edge_pts, fill=edge_color, outline="#64748B", width=1, smooth=False)

        # Main die face
        bg = "#F1F5F9" if rolling else "#FFFFFF"
        ready_to_roll = (
            self.engine is not None
            and self.engine.phase == "ROLL"
            and self.engine.current_player.role == "Human"
            and not self.animating
        )
        if flash > 0.05:
            border = "#FDE047" if value == 6 else ACCENT_GOLD
            bw = 3.5
        elif ready_to_roll:
            border = ACCENT_GOLD
            bw = 3.0
        elif value == 6 and not rolling:
            border = "#F59E0B"
            bw = 2.6
        else:
            border = "#94A3B8"
            bw = 2.2
        face_pts = rounded_poly(half, corner_r, dx=body_dx, dy=body_dy)
        c.create_polygon(face_pts, fill=bg, outline=border, width=bw, smooth=False)

        # Subtle glossy inner bevel highlight on top half of face
        gloss_pts = [
            *xform(-half * 0.72, -half * 0.78, body_dx, body_dy),
            *xform(half * 0.72, -half * 0.78, body_dx, body_dy),
            *xform(half * 0.72, -half * 0.42, body_dx, body_dy),
            *xform(-half * 0.72, -half * 0.42, body_dx, body_dy),
        ]
        c.create_polygon(gloss_pts, fill="#FFFFFF" if rolling else "#F8FAFC", outline="")

        # Pips (rotate & squash along with the face)
        pip_color = "#DC2626" if value == 1 else ("#B45309" if (value == 6 and not rolling) else "#0F172A")
        span = half * 1.56
        pip_rx = (7.4 if value == 1 else 6.0) * scale_x
        pip_ry = (7.4 if value == 1 else 6.0) * scale_y
        # Slight motion softening while spinning sideways
        eff_r = max(2.2, min(pip_rx, pip_ry))
        for px, py in DICE_PIPS[value]:
            lx = (px - 0.5) * span
            ly = (py - 0.5) * span
            sx, sy = xform(lx, ly, body_dx, body_dy)
            # Draw slight inner shadow ring under pip for recessed look
            c.create_oval(
                sx - eff_r, sy - eff_r - 0.7, sx + eff_r, sy + eff_r + 0.7,
                fill="#CBD5E1" if not rolling else "#94A3B8", outline="",
            )
            c.create_oval(
                sx - eff_r, sy - eff_r + 0.5, sx + eff_r, sy + eff_r + 0.5,
                fill=pip_color, outline="",
            )

    @staticmethod
    def _round_rect(
        canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, **kw
    ) -> int:
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return canvas.create_polygon(pts, smooth=True, **kw)

    # -----------------------------------------------------------------------
    # Token Rendering & Stacking
    # -----------------------------------------------------------------------

    def _compute_token_positions(self) -> Dict[Tuple[str, int], Tuple[float, float, float]]:
        """Return {(color, tid): (x_px, y_px, radius_px)} handling shared tiles cleanly."""
        assert self.engine is not None
        cs = self.CELL_PX
        base_rad = cs * 0.36
        positions: Dict[Tuple[str, int], Tuple[float, float, float]] = {}

        # Group tokens sharing exact rounded grid coord (except animated ones)
        groups: Dict[Tuple[float, float], List[Token]] = {}
        for color in self.engine.active_order:
            for tok in self.engine.players[color].tokens:
                key = (tok.color, tok.token_id)
                if key in self.anim_override:
                    r, c = self.anim_override[key]
                    x, y = self._cell_xy(r, c)
                    positions[key] = (x, y, base_rad)
                else:
                    rc = tok.grid_coord()
                    rounded = (round(rc[0], 2), round(rc[1], 2))
                    groups.setdefault(rounded, []).append(tok)

        for (r, c), toks in groups.items():
            cx, cy = self._cell_xy(r, c)
            n = len(toks)
            if n == 1:
                tok = toks[0]
                rad = cs * 0.25 if tok.is_finished else base_rad
                positions[(tok.color, tok.token_id)] = (cx, cy, rad)
            else:
                # Spread overlapping tokens neatly inside the tile
                rad = cs * (0.26 if n <= 4 else 0.22)
                spread = cs * 0.21
                for i, tok in enumerate(toks):
                    angle = 2 * math.pi * i / n - math.pi / 4
                    ox = spread * math.cos(angle)
                    oy = spread * math.sin(angle)
                    positions[(tok.color, tok.token_id)] = (cx + ox, cy + oy, rad)
        return positions

    def _redraw_fx(self) -> None:
        """Draw fading retreat trail dots and capture impact burst rings."""
        self.canvas.delete("fx")
        cs = self.CELL_PX
        # Trail puffs behind retreating eaten tokens
        for r, c, col_hex, age in self.trail_fx:
            tx, ty = self._cell_xy(r, c)
            fade = max(0.15, 1.0 - age / 8.0)
            rad = cs * (0.19 * fade)
            self.canvas.create_oval(
                tx - rad, ty - rad, tx + rad, ty + rad,
                fill=col_hex, outline="#FFFFFF" if age < 2 else "",
                width=1, stipple="gray50" if age >= 3 else "",
                tags="fx",
            )
        # Expanding impact ring on capture
        if self.impact_fx is not None:
            r, c, col_hex, prog = self.impact_fx
            cx, cy = self._cell_xy(r, c)
            outer_r = cs * (0.38 + prog * 0.72)
            inner_r = cs * (0.20 + prog * 0.45)
            self.canvas.create_oval(
                cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
                fill="", outline=ACCENT_GOLD,
                width=max(1.0, 5.0 * (1.0 - prog)), tags="fx",
            )
            self.canvas.create_oval(
                cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
                fill="", outline=col_hex,
                width=max(1.0, 3.5 * (1.0 - prog)), tags="fx",
            )
            # Burst sparks
            for i in range(8):
                ang = math.radians(i * 45 + prog * 25)
                sr = cs * (0.32 + prog * 0.62)
                sx = cx + sr * math.cos(ang)
                sy = cy + sr * math.sin(ang)
                dr = max(1.5, 4.2 * (1.0 - prog))
                self.canvas.create_oval(
                    sx - dr, sy - dr, sx + dr, sy + dr,
                    fill="#FEF08A" if i % 2 == 0 else col_hex,
                    outline="", tags="fx",
                )

    def _redraw_tokens(self) -> None:
        self._redraw_fx()
        self.canvas.delete("token")
        self.token_item_map.clear()
        if self.engine is None:
            return

        positions = self._compute_token_positions()
        valid_set = {(t.color, t.token_id) for t in self.valid_tokens}
        cur_color = self.engine.current_color

        # Draw non-movable tokens first, then active/movable on top
        ordered: List[Token] = []
        for c in self.engine.active_order:
            for t in self.engine.players[c].tokens:
                ordered.append(t)
        ordered.sort(key=lambda t: (
            (t.color, t.token_id) in self.anim_override,
            (t.color, t.token_id) in valid_set,
            t.color == cur_color,
        ))

        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)

        for tok in ordered:
            key = (tok.color, tok.token_id)
            x, y, rad = positions[key]
            lift = self.anim_lift.get(key, 0.0)
            draw_y = y - lift
            if lift > 0.5:
                rad *= (1.0 + min(lift, 14.0) * 0.012)
            cfg = PLAYER_CONFIG[tok.color]
            fill = str(cfg["color"])
            dark = str(cfg["dark"])
            is_valid = key in valid_set and not self.animating

            # Pulsing highlight ring for selectable tokens
            if is_valid:
                hr = rad + 3.5 + pulse * 3.5
                ring_id = self.canvas.create_oval(
                    x - hr, draw_y - hr, x + hr, draw_y + hr,
                    fill="", outline=ACCENT_GOLD, width=3.0,
                    tags=("token", "highlight"),
                )
                self.token_item_map[ring_id] = key

            # Drop shadow stays on the board surface while token hops up
            sh_r = rad * (1.0 - min(lift, 14.0) * 0.01)
            self.canvas.create_oval(
                x - sh_r + 1.5 + lift * 0.15,
                y - sh_r + 2.5 + lift * 0.12,
                x + sh_r + 1.5 + lift * 0.15,
                y + sh_r + 2.5 + lift * 0.12,
                fill="#0F172A", stipple="gray50", outline="", tags="token",
            )
            # Outer token body
            outer_id = self.canvas.create_oval(
                x - rad, draw_y - rad, x + rad, draw_y + rad,
                fill=fill, outline="#FFFFFF" if is_valid else dark,
                width=2.5 if is_valid else 1.8, tags="token",
            )
            # Inner glossy ring
            ir = rad * 0.56
            inner_id = self.canvas.create_oval(
                x - ir, draw_y - ir, x + ir, draw_y + ir,
                fill="#FFFFFF", outline=dark, width=1, tags="token",
            )
            # Center dot
            dr = rad * 0.30
            dot_id = self.canvas.create_oval(
                x - dr, draw_y - dr, x + dr, draw_y + dr,
                fill=fill, outline="", tags="token",
            )
            for item_id in (outer_id, inner_id, dot_id):
                self.token_item_map[item_id] = key

        # Keep active fireworks / win banner above tokens
        self.canvas.tag_raise("fireworks")

    def _start_pulse_loop(self) -> None:
        if self.pulse_job is not None:
            return

        def tick() -> None:
            self.pulse_phase += 0.32
            if (
                self.engine is not None
                and self.valid_tokens
                and not self.animating
                and self.engine.current_player.role == "Human"
            ):
                self._redraw_tokens()
            self.pulse_job = self.root.after(65, tick)

        tick()

    # -----------------------------------------------------------------------
    # UI Updates & Input Handlers
    # -----------------------------------------------------------------------

    def _add_log(self, msg: str) -> None:
        self.log_lines.append(msg)
        if len(self.log_lines) > 7:
            self.log_lines = self.log_lines[-7:]
        self.log_label.config(text="\n".join(self.log_lines))

    def _refresh_ui(self) -> None:
        if self.engine is None:
            return
        cur = self.engine.current_color
        cfg = PLAYER_CONFIG[cur]
        player = self.engine.current_player

        # Turn banner
        self.turn_dot.delete("all")
        if self.engine.phase == "GAME_OVER":
            winner = self.engine.finished_order[0]
            self.turn_dot.create_oval(
                2, 2, 18, 18,
                fill=str(PLAYER_CONFIG[winner]["color"]),
                outline="#FFFFFF", width=2,
            )
            self.turn_label.config(text=f"{winner} Wins!")
        else:
            self.turn_dot.create_oval(
                2, 2, 18, 18,
                fill=str(cfg["color"]), outline="#FFFFFF", width=2,
            )
            role = "You" if player.role == "Human" else "CPU"
            self.turn_label.config(text=f"{cur}'s Turn ({role})")

        # Status text
        self.status_label.config(text=self.engine.last_message)

        # Roll button state
        can_roll = (
            self.engine.phase == "ROLL"
            and player.role == "Human"
            and not self.animating
        )
        self.roll_btn.config(
            state="normal" if can_roll else "disabled",
            bg=ACCENT_GOLD if can_roll else BG_CARD,
            fg="#1E293B" if can_roll else TEXT_MUTED,
        )

        # Dice border updates nicely
        self._draw_dice(self.dice_display, rolling=False)

        # Player cards
        for color in PLAYER_ORDER:
            p = self.engine.players[color]
            widgets = self.player_cards[color]
            frame: tk.Frame = widgets["frame"]  # type: ignore[assignment]
            prog: tk.Label = widgets["prog"]    # type: ignore[assignment]
            is_turn = (
                p.active and color == cur and self.engine.phase != "GAME_OVER"
            )
            frame.config(
                highlightbackground=str(PLAYER_CONFIG[color]["color"]) if is_turn else BG_PANEL
            )
            if p.active:
                if p.rank is not None:
                    prog.config(text=f"★ {_ordinal(p.rank)}", fg=ACCENT_GOLD)
                else:
                    prog.config(text=f"{p.finished_count}/4", fg=TEXT_LIGHT)

        self.log_label.config(text="\n".join(self.log_lines))

    def _on_space_key(self, _event: tk.Event) -> None:
        if self.engine is None or self.animating:
            return
        if self.engine.phase == "ROLL" and self.engine.current_player.role == "Human":
            self._on_roll_clicked()

    def _on_reset_key(self, _event: tk.Event) -> None:
        if self.engine is not None:
            self._start_game()

    def _on_roll_clicked(self) -> None:
        if self.engine is None or self.animating:
            return
        if self.engine.phase != "ROLL" or self.engine.current_player.role != "Human":
            return
        self._perform_dice_roll()

    def _perform_dice_roll(self) -> None:
        if self.engine is None or self.animating:
            return
        self.animating = True
        self.valid_tokens = []
        self._redraw_tokens()
        self.roll_btn.config(state="disabled", bg=BG_CARD, fg=TEXT_MUTED)

        final_roll = self.engine.rng.randint(1, 6)
        self.sfx.play("dice_roll")
        # Progressive delays: fast spin at start, smooth slowdown before bounce-settle
        delays = [28, 30, 32, 35, 38, 42, 48, 56, 66, 78, 94, 114, 138]
        total_tumble = len(delays)
        last_face = self.dice_display

        def pick_next_face(prev: int) -> int:
            assert self.engine is not None
            choices = [v for v in (1, 2, 3, 4, 5, 6) if v != prev]
            return self.engine.rng.choice(choices)

        def finish_roll() -> None:
            if self.engine is None:
                return
            self.dice_display = final_roll
            self._draw_dice(final_roll, rolling=False)
            self.animating = False
            self.pending_job = None

            roller = self.engine.current_color
            roll, outcome, moves = self.engine.roll_dice(forced_value=final_roll)
            if outcome == "THREE_SIXES":
                self.sfx.play("capture")
                self._add_log(f"{roller}: rolled 6,6,6 — forfeited!")
                self._refresh_ui()
                self._maybe_trigger_cpu(delay=550)
            elif outcome == "NO_MOVES":
                self._add_log(f"{roller}: rolled {roll} (no move)")
                self._refresh_ui()
                self._maybe_trigger_cpu(delay=480)
            else:
                if roll == 6:
                    self.sfx.play("dice_six")
                self.valid_tokens = moves
                self._redraw_tokens()
                self._refresh_ui()
                if self.engine.current_player.role == "CPU":
                    chosen = self.engine.choose_ai_token(moves, roll)
                    self.pending_job = self.root.after(
                        380, lambda t=chosen: self._animate_and_apply(t)
                    )
                elif self.auto_move_single.get() and len(moves) == 1:
                    self.pending_job = self.root.after(
                        320, lambda t=moves[0]: self._animate_and_apply(t)
                    )

        # Bounce & glow settle sequence once final face lands
        settle_frames = [
            (0.0, 1.13, 0.90, 0.0, 1.00, 48),
            (0.0, 0.95, 1.07, 4.0, 0.78, 52),
            (0.0, 1.04, 0.97, 1.5, 0.52, 52),
            (0.0, 1.00, 1.00, 0.0, 0.25, 48),
            (0.0, 1.00, 1.00, 0.0, 0.00, 35),
        ]

        def settle(si: int) -> None:
            if self.engine is None:
                return
            if si < len(settle_frames):
                ang, sx, sy, lift, fl, ms = settle_frames[si]
                self._draw_dice(
                    final_roll, rolling=False,
                    angle_deg=ang, scale_x=sx, scale_y=sy, lift_px=lift, flash=fl,
                )
                self.pending_job = self.root.after(ms, lambda: settle(si + 1))
                return
            finish_roll()

        def tumble(i: int, prev_face: int) -> None:
            if self.engine is None:
                return
            if i < total_tumble:
                t = i / max(1, total_tumble - 1)  # 0.0 -> 1.0
                # Show random faces while tumbling, land on final_roll at the end
                face = final_roll if i == total_tumble - 1 else pick_next_face(prev_face)
                # Arc lift peaks early-mid roll and lands gently
                lift = max(0.0, math.sin(t * math.pi) * 14.0)
                # Alternating spin wobble decays smoothly to 0
                spin_dir = 1.0 if i % 2 == 0 else -1.0
                angle = spin_dir * (26.0 * (1.0 - t * 0.85))
                # Perspective flip squash so face appears to turn over
                squash = 0.62 + 0.38 * abs(math.cos(i * 1.15))
                if i % 2 == 0:
                    sx, sy = squash, 1.0 + (1.0 - squash) * 0.22
                else:
                    sx, sy = 1.0 + (1.0 - squash) * 0.22, squash
                self._draw_dice(
                    face, rolling=True,
                    angle_deg=angle, scale_x=sx, scale_y=sy, lift_px=lift, flash=0.0,
                )
                self.pending_job = self.root.after(
                    delays[i], lambda: tumble(i + 1, face)
                )
                return
            settle(0)

        tumble(0, last_face)

    def _on_board_click(self, event: tk.Event) -> None:
        if self.engine is None or self.animating:
            return
        if self.engine.phase != "MOVE" or self.engine.current_player.role != "Human":
            return

        # Check clicked canvas item (expand search slightly for forgiving clicks)
        hit = self.canvas.find_overlapping(
            event.x - 8, event.y - 8, event.x + 8, event.y + 8
        )
        valid_map = {(t.color, t.token_id): t for t in self.valid_tokens}
        clicked_token: Optional[Token] = None
        for item_id in reversed(hit):
            key = self.token_item_map.get(item_id)
            if key in valid_map:
                clicked_token = valid_map[key]
                break

        # Fallback: nearest valid token center within a generous radius
        if clicked_token is None:
            positions = self._compute_token_positions()
            best_dist = float(self.CELL_PX) * 0.72
            for tok in self.valid_tokens:
                tx, ty, _ = positions[(tok.color, tok.token_id)]
                dist = math.hypot(event.x - tx, event.y - ty)
                if dist <= best_dist:
                    best_dist = dist
                    clicked_token = tok

        if clicked_token is not None:
            self._animate_and_apply(clicked_token)

    def _animate_and_apply(self, token: Token) -> None:
        if self.engine is None or self.engine.dice_value is None or self.animating:
            return
        self.animating = True
        self.valid_tokens = []
        roll = self.engine.dice_value
        steps = self.engine.path_steps_for_move(token, roll)
        key = (token.color, token.token_id)

        # Build coordinate sequence along forward path with a subtle mid-step hop
        orig_progress = token.progress
        step_coords: List[Tuple[float, float]] = []
        for p in steps:
            token.progress = p
            step_coords.append(token.grid_coord())
        token.progress = orig_progress

        # Expand each step into (coord, lift_px) frames for a bouncy hop
        start_coord = token.grid_coord()
        hop_frames: List[Tuple[Tuple[float, float], float]] = []
        prev_rc = start_coord
        for rc in step_coords:
            mid_rc = ((prev_rc[0] + rc[0]) / 2.0, (prev_rc[1] + rc[1]) / 2.0)
            hop_frames.append((mid_rc, 11.0))
            hop_frames.append((rc, 0.0))
            prev_rc = rc

        frame_ms = 52 if len(step_coords) <= 6 else 40

        def finish_move_sequence(result: Dict[str, object]) -> None:
            self.impact_fx = None
            self.trail_fx = []
            self.anim_lift.clear()
            self.anim_override.clear()
            self.animating = False
            self.pending_job = None

            self._add_log(str(result["message"]))
            self._redraw_tokens()
            self._refresh_ui()

            if result["game_over"]:
                winner = self.engine.finished_order[0] if self.engine else token.color
                self._launch_fireworks(winner, grand=True)
                self.dialog_job = self.root.after(2600, self._show_game_over_dialog)
            else:
                if result["player_won"]:
                    self._launch_fireworks(token.color, grand=False)
                self._maybe_trigger_cpu(delay=1600 if result["player_won"] else 420)

        def build_return_coords(cap_tok: Token, from_prog: int) -> List[Tuple[float, float]]:
            """Build exact backward path coordinates from `from_prog` to start tile, then glide into yard."""
            saved = cap_tok.progress
            coords: List[Tuple[float, float]] = []
            for p in range(from_prog, -1, -1):
                cap_tok.progress = p
                coords.append(cap_tok.grid_coord())
            # Smoothly glide from start tile (progress 0) into home yard slot (-1)
            start_rc = coords[-1]
            cap_tok.progress = -1
            yard_rc = cap_tok.grid_coord()
            cap_tok.progress = saved
            for k in range(1, 5):
                frac = k / 4.0
                # Smooth ease-out curve into yard slot
                e = 1.0 - (1.0 - frac) * (1.0 - frac)
                coords.append((
                    start_rc[0] + (yard_rc[0] - start_rc[0]) * e,
                    start_rc[1] + (yard_rc[1] - start_rc[1]) * e,
                ))
            return coords

        def animate_capture_retreat(
            result: Dict[str, object],
            captured_from: List[Tuple[Token, int]],
            impact_rc: Tuple[float, float],
        ) -> None:
            # Build per-token backward paths (all start at the eaten tile)
            retreats: List[Tuple[Tuple[str, int], str, List[Tuple[float, float]]]] = []
            for cap_tok, old_prog in captured_from:
                ck = (cap_tok.color, cap_tok.token_id)
                col_hex = str(PLAYER_CONFIG[cap_tok.color]["color"])
                retreats.append((ck, col_hex, build_return_coords(cap_tok, old_prog)))
                self.anim_override[ck] = impact_rc

            max_len = max(len(r[2]) for r in retreats)
            # Keep retreat snappy regardless of distance (longer walks move faster)
            retreat_ms = max(24, min(58, 950 // max(1, max_len)))
            impact_color = str(PLAYER_CONFIG[token.color]["color"])

            def step_retreat(ri: int) -> None:
                if self.engine is None:
                    return
                # Fade existing trail dots
                self.trail_fx = [
                    (tr, tc, tcol, age + 1)
                    for (tr, tc, tcol, age) in self.trail_fx
                    if age + 1 < 8
                ]
                if ri < max_len:
                    for ck, col_hex, coords in retreats:
                        if ri < len(coords):
                            cur_rc = coords[ri]
                            prev_coord = coords[ri - 1] if ri > 0 else None
                            if prev_coord is not None:
                                self.trail_fx.append((prev_coord[0], prev_coord[1], col_hex, 0))
                            self.anim_override[ck] = cur_rc
                            # Small frantic bounce while retreating backward
                            self.anim_lift[ck] = 4.5 if (ri % 2 == 1 and ri < len(coords) - 1) else 0.0
                        else:
                            self.anim_override.pop(ck, None)
                            self.anim_lift.pop(ck, None)
                    self._redraw_tokens()
                    self.pending_job = self.root.after(retreat_ms, lambda: step_retreat(ri + 1))
                    return

                # Brief fade-out of remaining trail puffs
                if self.trail_fx:
                    self._redraw_tokens()
                    self.pending_job = self.root.after(45, lambda: step_retreat(ri + 1))
                    return

                finish_move_sequence(result)

            # Impact burst + shake before the eaten token retreats backward
            burst_frames = 7

            def impact_burst(bi: int) -> None:
                if self.engine is None:
                    return
                if bi == 0:
                    self.sfx.play("capture")
                if bi < burst_frames:
                    prog = bi / max(1, burst_frames - 1)
                    self.impact_fx = (impact_rc[0], impact_rc[1], impact_color, prog)
                    shake = (0.14 if bi % 2 == 0 else -0.14) * (1.0 - prog)
                    for ck, _, _ in retreats:
                        self.anim_override[ck] = (impact_rc[0], impact_rc[1] + shake)
                        self.anim_lift[ck] = 6.0 * (1.0 - prog)
                    self._redraw_tokens()
                    self.pending_job = self.root.after(38, lambda: impact_burst(bi + 1))
                    return
                self.impact_fx = None
                step_retreat(0)

            impact_burst(0)

        def hop(idx: int) -> None:
            if self.engine is None:
                return
            if idx < len(hop_frames):
                rc, lift = hop_frames[idx]
                self.anim_override[key] = rc
                self.anim_lift[key] = lift
                if lift == 0.0:
                    self.sfx.play("step")
                self._redraw_tokens()
                self.pending_job = self.root.after(frame_ms, lambda: hop(idx + 1))
                return

            self.anim_override.pop(key, None)
            self.anim_lift.pop(key, None)

            # Apply rules now; if any opponent token was eaten, animate it backward along its path
            result = self.engine.apply_move(token)
            captured_from: List[Tuple[Token, int]] = result["captured_from"]  # type: ignore[assignment]
            if captured_from:
                impact_rc = token.grid_coord()
                # Re-render status/board immediately so attacker sits on top during burst
                self._refresh_ui()
                animate_capture_retreat(result, captured_from, impact_rc)
                return

            if result["finished_token"] and not result["player_won"] and not result["game_over"]:
                self.sfx.play("home")
            finish_move_sequence(result)

        hop(0)

    def _maybe_trigger_cpu(self, delay: int = 420) -> None:
        if self.engine is None or self.engine.phase != "ROLL":
            return
        if self.engine.current_player.role != "CPU":
            return
        if self.pending_job is not None:
            try:
                self.root.after_cancel(self.pending_job)
            except tk.TclError:
                pass
        self.pending_job = self.root.after(delay, self._perform_dice_roll)

    # -----------------------------------------------------------------------
    # Celebration Fireworks / Burst Crackers
    # -----------------------------------------------------------------------

    CRACKER_PALETTE = [
        "#FDE047", "#FBBF24", "#F87171", "#FB7185",
        "#4ADE80", "#34D399", "#38BDF8", "#A78BFA", "#FFFFFF",
    ]

    def _launch_fireworks(self, winner_color: str, grand: bool = False) -> None:
        """Start bursting celebratory firecrackers on the board with sound."""
        if self.fireworks_job is not None:
            try:
                self.root.after_cancel(self.fireworks_job)
            except tk.TclError:
                pass
            self.fireworks_job = None

        self.fireworks_grand = grand
        self.fireworks_ticks_left = 155 if grand else 68
        self.win_banner_color = str(PLAYER_CONFIG[winner_color]["color"])
        if grand:
            self.win_banner_text = f"🎉 {winner_color.upper()} WINS! 🎉"
        else:
            rank = self.engine.players[winner_color].rank if self.engine else None
            self.win_banner_text = f"★ {winner_color.upper()} FINISHED {_ordinal(rank).upper()}! ★"

        self.sfx.play("win_crackers")

        # Immediate opening volley of bursting crackers so there's zero wait
        sz = float(self.CANVAS_PX)
        opening = (
            [(sz * 0.25, sz * 0.28), (sz * 0.75, sz * 0.30), (sz * 0.50, sz * 0.22)]
            if grand
            else [(sz * 0.50, sz * 0.30), (sz * 0.30, sz * 0.38)]
        )
        for bx, by in opening:
            self._explode_cracker(bx, by, winner_color)
        # Launch rockets upward from bottom edge
        self._spawn_rocket(winner_color)
        if grand:
            self._spawn_rocket(winner_color)

        self._tick_fireworks()

    def _spawn_rocket(self, accent_color: str) -> None:
        rng = self.engine.rng if self.engine else random.Random()
        sz = float(self.CANVAS_PX)
        x = rng.uniform(sz * 0.14, sz * 0.86)
        target_y = rng.uniform(sz * 0.14, sz * 0.52)
        speed = rng.uniform(11.5, 16.5)
        self.rockets.append({
            "x": x,
            "y": sz - 8.0,
            "vx": rng.uniform(-1.4, 1.4),
            "vy": -speed,
            "target_y": target_y,
            "accent": accent_color,
        })

    def _explode_cracker(
        self, x: float, y: float, accent_color: str, play_sound: bool = False
    ) -> None:
        rng = self.engine.rng if self.engine else random.Random()
        if play_sound:
            self.sfx.play("cracker_pop")
        base_hex = str(PLAYER_CONFIG[accent_color]["color"])
        palette = self.CRACKER_PALETTE + [base_hex, base_hex]
        burst_color = rng.choice(palette)
        alt_color = rng.choice(palette)
        count = rng.randint(24, 34)
        self.cracker_flashes.append({"x": x, "y": y, "r": 8.0, "max_r": 54.0, "color": burst_color, "life": 1.0})
        for i in range(count):
            ang = (2.0 * math.pi * i / count) + rng.uniform(-0.12, 0.12)
            spd = rng.uniform(2.6, 8.2)
            col = burst_color if i % 3 != 0 else (alt_color if i % 2 == 0 else "#FFFFFF")
            life = rng.randint(18, 30)
            self.sparks.append({
                "x": x,
                "y": y,
                "px": x,
                "py": y,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd,
                "color": col,
                "life": life,
                "max_life": life,
                "size": rng.uniform(2.4, 4.4),
            })

    def _tick_fireworks(self) -> None:
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            self.fireworks_job = None
            return

        rng = self.engine.rng if self.engine else random.Random()

        # Periodically launch new rockets while celebration is active
        if self.fireworks_ticks_left > 18:
            chance = 0.24 if self.fireworks_grand else 0.16
            if rng.random() < chance and len(self.rockets) < 4:
                colors = self.engine.active_order if self.engine else PLAYER_ORDER
                self._spawn_rocket(rng.choice(colors))

        # Update rockets
        next_rockets: List[Dict[str, float]] = []
        for rk in self.rockets:
            rk["x"] += rk["vx"]
            rk["y"] += rk["vy"]
            rk["vy"] += 0.14
            if rk["y"] <= rk["target_y"] or rk["vy"] >= -1.0:
                play_pop = self.fireworks_grand and (self.fireworks_ticks_left < 95) and (rng.random() < 0.55)
                self._explode_cracker(rk["x"], rk["y"], str(rk["accent"]), play_sound=play_pop)
            else:
                next_rockets.append(rk)
        self.rockets = next_rockets

        # Update flash rings
        next_flashes: List[Dict[str, object]] = []
        for fl in self.cracker_flashes:
            fl["life"] = float(fl["life"]) - 0.16
            fl["r"] = float(fl["r"]) + (float(fl["max_r"]) - float(fl["r"])) * 0.34
            if float(fl["life"]) > 0.0:
                next_flashes.append(fl)
        self.cracker_flashes = next_flashes

        # Update sparks with gravity + drag
        next_sparks: List[Dict[str, object]] = []
        for sp in self.sparks:
            sp["px"] = sp["x"]
            sp["py"] = sp["y"]
            sp["x"] = float(sp["x"]) + float(sp["vx"])
            sp["y"] = float(sp["y"]) + float(sp["vy"])
            sp["vx"] = float(sp["vx"]) * 0.94
            sp["vy"] = float(sp["vy"]) * 0.94 + 0.19
            sp["life"] = int(sp["life"]) - 1
            if int(sp["life"]) > 0:
                next_sparks.append(sp)
        self.sparks = next_sparks

        self._draw_fireworks()
        self.fireworks_ticks_left = max(0, self.fireworks_ticks_left - 1)

        if self.fireworks_ticks_left > 0 or self.rockets or self.sparks or self.cracker_flashes:
            self.fireworks_job = self.root.after(34, self._tick_fireworks)
        else:
            self.canvas.delete("fireworks")
            self.win_banner_text = ""
            self.fireworks_job = None

    def _draw_fireworks(self) -> None:
        c = self.canvas
        c.delete("fireworks")

        # Flash rings
        for fl in self.cracker_flashes:
            x, y, r = float(fl["x"]), float(fl["y"]), float(fl["r"])
            life = float(fl["life"])
            c.create_oval(
                x - r, y - r, x + r, y + r,
                fill="", outline=str(fl["color"]),
                width=max(1.0, 4.5 * life), tags="fireworks",
            )

        # Rising rockets
        for rk in self.rockets:
            x, y = rk["x"], rk["y"]
            c.create_line(
                x, y, x - rk["vx"] * 2.5, y - rk["vy"] * 2.0,
                fill="#FEF08A", width=3, capstyle="round", tags="fireworks",
            )
            c.create_oval(
                x - 3.5, y - 3.5, x + 3.5, y + 3.5,
                fill="#FFFFFF", outline="#F59E0B", width=1, tags="fireworks",
            )

        # Bursting sparks with motion trails
        for sp in self.sparks:
            x, y = float(sp["x"]), float(sp["y"])
            px, py = float(sp["px"]), float(sp["py"])
            ratio = int(sp["life"]) / max(1, int(sp["max_life"]))
            rad = max(1.0, float(sp["size"]) * ratio)
            col = str(sp["color"])
            c.create_line(
                px, py, x, y,
                fill=col, width=max(1.0, rad * 1.15),
                capstyle="round", tags="fireworks",
            )
            c.create_oval(
                x - rad, y - rad, x + rad, y + rad,
                fill="#FFFFFF" if ratio > 0.65 else col,
                outline="", tags="fireworks",
            )

        # Celebratory banner pill across center of board
        if self.win_banner_text:
            cx = self.CANVAS_PX / 2.0
            cy = self.CANVAS_PX / 2.0
            bw, bh = 360.0, 68.0
            self._round_rect_tagged(
                c, cx - bw / 2 + 3, cy - bh / 2 + 4, cx + bw / 2 + 3, cy + bh / 2 + 4,
                16, tag="fireworks", fill="#0F172A", outline="",
            )
            self._round_rect_tagged(
                c, cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2,
                16, tag="fireworks", fill="#1E293B", outline=self.win_banner_color, width=3.5,
            )
            c.create_text(
                cx, cy, text=self.win_banner_text,
                font=("Segoe UI", 18, "bold"),
                fill="#FEF08A", tags="fireworks",
            )

    @staticmethod
    def _round_rect_tagged(
        canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float,
        r: float, tag: str, **kw,
    ) -> int:
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return canvas.create_polygon(pts, smooth=True, tags=tag, **kw)

    def _show_game_over_dialog(self) -> None:
        self.dialog_job = None
        if self.engine is None:
            return
        lines = []
        for idx, color in enumerate(self.engine.finished_order, start=1):
            role = self.engine.players[color].role
            lines.append(f"{_ordinal(idx)}: {color} ({role})")
        summary = "Final Standings:\n\n" + "\n".join(lines)
        play_again = messagebox.askyesno("Game Over!", summary + "\n\nPlay again?")
        if play_again:
            self._start_game()


def main() -> None:
    root = tk.Tk()
    LudoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
