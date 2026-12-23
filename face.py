"""Draws the pet: ears by what it is, a face by how it feels."""

from __future__ import annotations

import tkinter as tk

from pet import WARNING, Pet

WIDTH, HEIGHT = 180, 150
LINE = "#33302b"
COLOURS = ("#f2b872", "#9cc3e6", "#c9b2e8", "#a8d5a2", "#f3a7a0", "#f0d36b")
GREY = "#bdbab4"

EARS = {
    "pointed": {"cat", "kitten", "fox", "gato", "gata", "raposa"},
    "floppy": {"dog", "puppy", "cão", "cao", "cadela", "cachorro"},
    "long": {"rabbit", "bunny", "hare", "coelho", "coelha", "lebre"},
}


class Face:
    """A canvas with the pet on it, breathing and blinking."""

    def __init__(self, parent: tk.Misc, pet: Pet) -> None:
        self.canvas = tk.Canvas(parent, width=WIDTH, height=HEIGHT, highlightthickness=0)
        self.pet = pet
        self.beat = 0
        self._move()

    def _move(self) -> None:
        self.draw()
        if self.pet.alive:
            self.beat += 1
            # An unhappy pet breathes more slowly.
            self.canvas.after(450 if self.pet.mood() == "Happy" else 900, self._move)

    def draw(self) -> None:
        c, pet = self.canvas, self.pet
        c.delete("all")
        kind = pet.animal_type.casefold()
        colour = COLOURS[sum(map(ord, kind)) % len(COLOURS)] if pet.alive else GREY
        y = 4 if pet.alive and self.beat % 2 else 0

        c.create_oval(50, 134, 130, 144, fill="#c9c6bf", outline="")
        self._ears(kind, colour, y)
        c.create_oval(40, 38 + y, 140, 140, fill=colour, outline=LINE, width=2)

        for x in (70, 110):
            if not pet.alive:
                c.create_line(x - 6, 76, x + 6, 88, fill=LINE, width=2)
                c.create_line(x - 6, 88, x + 6, 76, fill=LINE, width=2)
            elif self.beat % 7 == 6:
                c.create_line(x - 6, 82 + y, x + 6, 82 + y, fill=LINE, width=2)
            else:
                c.create_oval(x - 5, 75 + y, x + 5, 89 + y, fill=LINE, outline="")

        if not pet.alive or pet.mood() == "Unhappy":
            c.create_arc(76, 102 + y, 104, 122 + y, start=20, extent=140, style="arc", outline=LINE, width=2)
        elif pet.food < 2 * WARNING or pet.excitement < 2 * WARNING:
            c.create_line(80, 107 + y, 100, 107 + y, fill=LINE, width=2)
        else:
            c.create_arc(74, 90 + y, 106, 114 + y, start=200, extent=140, style="arc", outline=LINE, width=2)

    def _ears(self, kind: str, colour: str, y: int) -> None:
        c = self.canvas
        style = next((name for name, kinds in EARS.items() if kind in kinds), None)
        look = {"fill": colour, "outline": LINE, "width": 2}
        if style == "pointed":
            c.create_polygon(50, 72 + y, 52, 26 + y, 86, 46 + y, **look)
            c.create_polygon(130, 72 + y, 128, 26 + y, 94, 46 + y, **look)
        elif style == "floppy":
            c.create_oval(24, 48 + y, 56, 104 + y, **look)
            c.create_oval(124, 48 + y, 156, 104 + y, **look)
        elif style == "long":
            c.create_oval(58, 4 + y, 82, 62 + y, **look)
            c.create_oval(98, 4 + y, 122, 62 + y, **look)
