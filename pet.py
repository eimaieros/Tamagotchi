"""The pet itself — all of the rules, none of the windowing.

Separated from `main.py` on purpose. In the original everything lived in one
file with the state changes tangled into the button handlers, which meant the
rules could only be exercised by clicking. Pulled out, they are ordinary
functions with ordinary return values, and `test_pet.py` can hold them to
account.
"""

from __future__ import annotations

import json
import math
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

MAX = 100
WARNING = 20

# One state change every thirty seconds while the window is open, with the same
# rate applied to time away. At the original one-second rate a new pet starved
# in 25 seconds; this keeps the stakes without turning the toy into an alarm.
# It lives here because persistence and the window must share one clock.
TICK_SECONDS = 30.0

# How much unattended decay actually counts. Twenty moments take a new pet from
# 50 food to 10: the absence has a visible, urgent consequence, but the player
# still gets one chance to recover. The previous twelve-hour cap sounded kind
# and was not — at this decay rate the pet died after only 25 moments, so every
# sufficiently long absence had exactly the same dead-on-arrival result.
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

    # Wall-clock seconds, set whenever the pet is saved. Not monotonic on
    # purpose: monotonic clocks reset when the machine reboots, and the thing
    # being measured here is how long the *player* was gone.
    last_seen: float = field(default_factory=time.time)

    # ── the things you can do to it ──────────────────────────────────────────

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
        """Say something. Talking is company, so it cheers the pet up.

        THE BUG THIS FIXES. The original did `self.excitement -= 5` here, so
        talking to your pet made it *less* excited — the one interaction that
        should obviously be positive quietly worked against you. Nothing in the
        interface said so, which is the worst kind of wrong: the model and the
        player's mental model disagree and the player is never told.
        """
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
        """Teach a word.

        The original appended whatever came out of the entry box, including an
        empty string — so a stray click added `""` to the vocabulary and the pet
        would later "say" nothing at all, apparently at random. Duplicates piled
        up the same way and skewed what it said.
        """
        if not self.alive:
            return "..."
        word = word.strip()
        if not word:
            return "Type a word first."
        if word in self.vocab:
            return f"{self.name} already knows that one."
        self.vocab.append(word)
        return f"You taught {self.name} the word: {word}"

    # ── time passing ─────────────────────────────────────────────────────────

    def tick(self) -> str | None:
        """One unit of time.

        THE MISSING FEATURE. The original had no clock. Food and excitement only
        ever moved when you pressed a button, so a pet left alone was a pet
        perfectly preserved — which makes it a menu, not a Tamagotchi. The whole
        idea of the toy is that neglect costs something.
        """
        if not self.alive:
            return None

        self.food = max(self.food - 2, 0)
        self.excitement = max(self.excitement - 1, 0)

        if self.food == 0:
            self.alive = False
            return f"{self.name} starved."
        if self.food == WARNING:
            return "I'm getting hungry..."
        if self.excitement == WARNING:
            return "I'm getting bored..."
        return None

    # ── how it is doing ──────────────────────────────────────────────────────

    def mood(self) -> str:
        if not self.alive:
            return "Deceased"
        if self.food < WARNING or self.excitement < WARNING:
            return "Unhappy"
        return "Happy"


    # ── surviving the window ─────────────────────────────────────────────────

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
    def from_dict(cls, data: dict) -> "Pet":
        """Rebuild from a save file, distrusting every field in it.

        A save file is just a file. It can be hand-edited, half-written by a
        machine that lost power mid-save, or left behind by an older version
        with a different shape. Every value is clamped or replaced rather than
        believed, because a Pet built from nonsense fails somewhere far away
        from the nonsense that caused it.
        """
        def inteiro(key: str, default: int) -> int:
            valor = data.get(key, default)
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
            ):
                return default
            return max(0, min(MAX, int(valor)))

        nome = data.get("name")
        if not isinstance(nome, str) or not nome.strip():
            nome = "Nameless"

        tipo = data.get("animal_type")
        if not isinstance(tipo, str) or not tipo.strip():
            tipo = "creature"

        vocab = data.get("vocab")
        if not isinstance(vocab, list):
            vocab = list(GREETINGS)
        else:
            # An empty string in here is the original bug, and a save file is a
            # second door into it.
            vocab = list(dict.fromkeys(
                w.strip() for w in vocab if isinstance(w, str) and w.strip()
            ))
            if not vocab:
                vocab = list(GREETINGS)

        visto = data.get("last_seen")
        if (
            not isinstance(visto, (int, float))
            or isinstance(visto, bool)
            or not math.isfinite(visto)
        ):
            visto = time.time()

        vivo = data.get("alive", True)
        if not isinstance(vivo, bool):
            vivo = True

        return cls(
            name=nome.strip(),
            animal_type=tipo.strip(),
            food=inteiro("food", 50),
            excitement=inteiro("excitement", 50),
            alive=vivo,
            vocab=vocab,
            last_seen=float(visto),
        )

    def save(self, path: Path) -> None:
        """Write the save file, atomically.

        Write-then-rename, because writing in place means a crash halfway
        through leaves a truncated JSON file where a valid one used to be — and
        the next launch cannot read it. The rename is the only step that has to
        be atomic, and on every platform this program runs on, it is.
        """
        self.last_seen = time.time()
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        temp.replace(path)

    @classmethod
    def load(cls, path: Path) -> "Pet | None":
        """Read the save file, or None if there is not a usable one.

        Returns None rather than raising: a corrupt save should send you to the
        naming screen, not to a stack trace.
        """
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        return cls.from_dict(data)

    def catch_up(self, now: float | None = None) -> int:
        """Apply the time that passed while nobody was looking.

        This is the half of persistence that matters. Restoring the numbers
        exactly as they were would mean a week away costs nothing, and a pet
        that cannot be neglected is a pet that cannot be cared for either —
        there is no game left.

        Returns the number of ticks ACTUALLY APPLIED, which is not the same as
        the number of ticks that elapsed. Offline decay is capped at twenty
        moments: enough to make a long absence urgent, but not enough to kill a
        healthy new pet before the player can respond. The first version
        returned the elapsed count, so the window could report thousands of
        moments when only a handful of state changes had happened. The number
        the player wants is the number of things that happened to their pet.
        """
        agora = time.time() if now is None else now
        elapsed = agora - self.last_seen
        self.last_seen = agora

        # Negative means the clock moved backwards — a timezone change, an NTP
        # correction, a hand-edited file. Not a reason to punish anyone.
        if elapsed <= 0:
            return 0

        elapsed = min(elapsed, MAX_AWAY_SECONDS)
        aplicados = 0

        for _ in range(int(elapsed // TICK_SECONDS)):
            if not self.alive:
                break
            self.tick()
            aplicados += 1
        return aplicados


def archive_save(path: Path) -> Path | None:
    """Move the current pet to one recoverable backup before starting over.

    A reset that unlinks the only save turns one mistaken confirmation into
    irreversible data loss. Keep one previous pet beside the live save instead.
    ``Path.replace`` is deliberate: the backup always means "the pet before
    this one", not an unbounded pile of personal state files.
    """
    if not path.exists():
        return None
    backup = previous_save_path(path)
    path.replace(backup)
    return backup


def previous_save_path(path: Path) -> Path:
    """The one well-known backup path shared by the model and the UI."""
    return path.with_name(f"{path.stem}.previous{path.suffix}")


def restore_save(path: Path) -> bool:
    """Restore a valid previous pet into the live slot.

    Validate before replacing anything. A corrupt backup must not overwrite a
    usable or merely hand-repairable live file just because the button exists.
    """
    backup = previous_save_path(path)
    if Pet.load(backup) is None:
        return False
    backup.replace(path)
    return True
