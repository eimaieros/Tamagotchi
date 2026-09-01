# Virtual pet

A Tamagotchi in Python and Tkinter. Name it, feed it, play with it, teach it
words. Neglect it and it dies.

[![CI](https://github.com/eimaieros/Tamagotchi/actions/workflows/ci.yml/badge.svg)](https://github.com/eimaieros/Tamagotchi/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![40 tests](https://img.shields.io/badge/tests-40-brightgreen)

```bash
python main.py
```

Tkinter ships with Python. Nothing to install.

---

## Why this repository is worth two minutes

I wrote this in February 2025, early on in learning Python. I came back to it in
August 2026, and the interesting part is not the code — it is a small Tkinter
toy — it is what a year of writing software lets you see in your own work.

## What was wrong

### It could not be started

```python
PhotoImage(file="tamagochi egg.png")
```

That path is resolved against the working directory. Run the program from the
repository root — the obvious thing to do — and Tkinter raises `TclError`
before the window ever appears. It only worked if you had already `cd`'d into
the folder, which is the state the author is always in and nobody else ever is.

The first thing a stranger tries is the thing I never tried.

### Talking to your pet made it unhappy

```python
def talk(self):
    self.excitement -= 5
```

The one interaction that is obviously friendly quietly worked against you, and
nothing in the interface said so. That is the worst kind of wrong: the model and
the player's mental model disagree, and the player is never told which of them
is broken.

### There was no clock

Food and excitement only ever moved when you pressed a button. A pet left alone
was a pet perfectly preserved — so it was a menu, not a Tamagotchi. The entire
idea of the toy is that neglect costs something. There is a tick every thirty
seconds; the same clock is used while the application is closed.

### Teaching an empty string worked

The entry box was appended straight to the vocabulary, so a stray click on
**Teach** added `""` — and the pet would later "say" nothing at all, apparently
at random. Duplicates piled up the same way and skewed what it said.

### The button did nothing and never said why

Leaving a field blank on the naming screen made **Create pet** silently do
nothing. It looked broken. It now says *"Both fields, please."*

### Closing the window deleted the pet

This one is not a bug so much as a missing half. A Tamagotchi is a thing that
keeps existing while you are not looking, and neglect is the only stake it has.
If the state dies with the process then leaving is free — and a game where
leaving is free is a menu with a picture on it.

It saves to `pet.json` next to the script, after every interaction, on every tick and on the way out,
write-then-rename so a crash mid-save cannot destroy a good file. On launch it
resumes, and applies the time you were away at the same rate as the clock while
the window is open.

Offline decay is capped at twenty simulated moments. A long absence therefore
takes a healthy new pet from 50 food to an urgent but recoverable 10 instead of
killing it before the first frame. The absence still matters, but reopening on
Monday is a decision rather than a bereavement.

The save file is read with the assumption that it is hostile — hand-edited,
half-written by a machine that lost power, or left behind by an older version.
Every field is clamped or replaced rather than believed, because a `Pet` built
from nonsense fails somewhere far away from the nonsense that caused it.

### Everything was in one file

The rules were tangled into the button handlers, which meant the only way to
exercise them was to click. Pulling `Pet` into `pet.py` did not change a single
rule and made all forty tests below possible.

### A dead pet was a dead end

Once a saved pet died, the only route back to the naming screen was knowing to
delete `pet.json` by hand. **New pet…** now confirms the choice, archives the
latest state as `pet.previous.json`, and returns to creation without growing the
Python call stack. The naming screen exposes **Restore _name_** whenever that
backup is valid; a corrupt backup is never allowed to replace the live file.
The bars also carry their numeric values in text, so their length is not the
only way to read food and excitement.

---

## Tests

```bash
pip install pytest
pytest -q          # 40 tests, no Tkinter needed
```

Each one corresponds to something that was broken or unproven. The one I like
most:

```python
def test_two_pets_do_not_share_a_vocabulary():
    a, b = Pet("A", "dog"), Pet("B", "cat")
    a.teach("so-do-a")
    assert "so-do-a" not in b.vocab
```

A mutable default argument would have made `vocab` shared between every pet ever
created. It is the most common way to get this wrong in Python, it costs one
line to avoid — `field(default_factory=...)` — and without a test nothing tells
you which of the two you wrote.

## Files

```
pet.py        the rules — food, excitement, vocabulary, the clock, death, saving
main.py       the Tkinter window, and nothing else
test_pet.py   40 tests
egg.png       the egg on the naming screen
pet.json      the save file, written next to the script (gitignored)
pet.previous.json  the one recoverable backup made by New pet… (gitignored)
```

## What it still is not

- No sprite and no animation — the egg appears once, on the naming screen.
- The first balance was not playable: a new pet starved in 25 seconds. A live
  tick now represents 30 seconds, giving about 12.5 minutes from half-full to
  empty; offline catch-up stops after twenty ticks so a healthy pet survives a
  long absence. Further tuning should still come from play-testing rather than
  guesswork.

## Licence

MIT © [Rodrigo Figueiredo](https://rodrigofigueiredo.dev)
