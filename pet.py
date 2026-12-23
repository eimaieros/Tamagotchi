"""The pet: its rules, its clock and its save file. The window is in main.py."""

from __future__ import annotations

import json
import math
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

MAX = 100
WARNING = 20

# With the window open or closed. A new pet lasts about twelve minutes unfed.
TICK_SECONDS = 30.0

# Twenty ticks take a new pet from 50 food to 10.
MAX_AWAY_TICKS = 20
MAX_AWAY_SECONDS = MAX_AWAY_TICKS * TICK_SECONDS

GREETINGS = ("Hello!", "I'm happy!", "Let's play!")


@dataclass
class Pet:
    name: str
    animal_type: str

    food: int = 50
    excitement: int = 50
    alive: bool = True
    vocab: list[str] = field(default_factory=lambda: list(GREETINGS))

    # Wall-clock time: a monotonic clock starts again when the computer does.
    last_seen: float = field(default_factory=time.time)

    # --- The things you can do to it ---

    def feed(self) -> str:
        if not self.alive:
            return f"{self.name} is beyond feeding."
        self.food = min(self.food + 10, MAX)
        if self.food == MAX:
            return "*Nomnomnom* — I'm full!"
        if self.food < WARNING:
            return "*Nomnomnom* — I'm still hungry!"
        return "*Nomnomnom* Mmmmm. Thank you!"

    def talk(self) -> str:
        """Say something. It likes the company."""
        if not self.alive:
            return "..."
        self.excitement = min(self.excitement + 3, MAX)
        return random.choice(self.vocab)

    def play(self) -> str:
        if not self.alive:
            return f"{self.name} cannot play any more."
        self.excitement = min(self.excitement + 10, MAX)
        self.food = max(self.food - 5, 0)
        if self.food == 0:
            self.alive = False
            return f"{self.name} was too hungry to keep playing."
        if self.excitement == MAX:
            return "Woohoo! I'm really happy!"
        if self.excitement < WARNING:
            return "...I'm bored."
        return "Woohoo!"

    def teach(self, word: str) -> str:
        """Teach it a word to say."""
        if not self.alive:
            return "..."
        word = word.strip()
        if not word:
            return "Type a word first."
        if word in self.vocab:
            return f"{self.name} already knows that one."
        self.vocab.append(word)
        return f"You taught {self.name} the word: {word}"

    # --- Time passing ---

    def tick(self) -> str | None:
        """Thirty seconds go by. Says something if it matters."""
        if not self.alive:
            return None

        food, excitement = self.food, self.excitement
        self.food = max(food - 2, 0)
        self.excitement = max(excitement - 1, 0)

        if self.food == 0:
            self.alive = False
            return f"{self.name} starved."
        # On the way past the mark: after a game food is odd, and never lands on it.
        if food > WARNING >= self.food:
            return "I'm getting hungry..."
        if excitement > WARNING >= self.excitement:
            return "I'm getting bored..."
        return None

    # --- How it is doing ---

    def mood(self) -> str:
        if not self.alive:
            return "Deceased"
        if self.food < WARNING or self.excitement < WARNING:
            return "Unhappy"
        return "Happy"

    # --- Surviving the window ---

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "animal_type": self.animal_type,
            "food": self.food,
            "excitement": self.excitement,
            "alive": self.alive,
            "vocab": list(self.vocab),
            "last_seen": self.last_seen,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Pet:
        """A pet from a save file, with whatever makes no sense in it replaced."""
        def number(key: str, default: int) -> int:
            value = data.get(key, default)
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
            ):
                return default
            return max(0, min(MAX, int(value)))

        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            name = "Nameless"

        kind = data.get("animal_type")
        if not isinstance(kind, str) or not kind.strip():
            kind = "creature"

        vocab = data.get("vocab")
        if not isinstance(vocab, list):
            vocab = list(GREETINGS)
        else:
            vocab = list(dict.fromkeys(
                w.strip() for w in vocab if isinstance(w, str) and w.strip()
            ))
            if not vocab:
                vocab = list(GREETINGS)

        seen = data.get("last_seen")
        if (
            not isinstance(seen, (int, float))
            or isinstance(seen, bool)
            or not math.isfinite(seen)
        ):
            seen = time.time()

        alive = data.get("alive", True)
        if not isinstance(alive, bool):
            alive = True

        return cls(
            name=name.strip(),
            animal_type=kind.strip(),
            food=number("food", 50),
            excitement=number("excitement", 50),
            alive=alive,
            vocab=vocab,
            last_seen=float(seen),
        )

    def save(self, path: Path) -> None:
        """Write to another file and rename it, so a crash halfway leaves the old one."""
        self.last_seen = time.time()
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        temp.replace(path)

    @classmethod
    def load(cls, path: Path) -> Pet | None:
        """The saved pet, or None if there is none that can be read."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        return cls.from_dict(data)

    def catch_up(self, now: float | None = None) -> int:
        """Live through the time since it was last seen, and say how many ticks that was.

        Twenty at most: a new pet that was left for a week is starving, not dead."""
        now = time.time() if now is None else now
        elapsed = now - self.last_seen
        self.last_seen = now

        if elapsed <= 0:  # the clock was put back
            return 0

        elapsed = min(elapsed, MAX_AWAY_SECONDS)
        applied = 0

        for _ in range(int(elapsed // TICK_SECONDS)):
            if not self.alive:
                break
            self.tick()
            applied += 1
        return applied


def archive_save(path: Path) -> Path | None:
    """Keep the pet as the previous one, before starting another."""
    if not path.exists():
        return None
    backup = previous_save_path(path)
    path.replace(backup)
    return backup


def previous_save_path(path: Path) -> Path:
    """Where the previous pet is kept."""
    return path.with_name(f"{path.stem}.previous{path.suffix}")


def restore_save(path: Path) -> bool:
    """Bring the previous pet back, if it can be read."""
    backup = previous_save_path(path)
    if Pet.load(backup) is None:
        return False
    backup.replace(path)
    return True
