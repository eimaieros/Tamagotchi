"""The pet itself — all of the rules, none of the windowing.

Separated from `main.py` on purpose. In the original everything lived in one
file with the state changes tangled into the button handlers, which meant the
rules could only be exercised by clicking. Pulled out, they are ordinary
functions with ordinary return values, and `test_pet.py` can hold them to
account.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

MAX = 100
WARNING = 20

GREETINGS = ("Hello!", "I'm happy!", "Let's play!")


@dataclass
class Pet:
    name: str
    animal_type: str

    food: int = 50
    excitement: int = 50
    alive: bool = True
    vocab: list[str] = field(default_factory=lambda: list(GREETINGS))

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
