# Virtual pet

[![CI](https://github.com/eimaieros/Tamagotchi/actions/workflows/ci.yml/badge.svg)](https://github.com/eimaieros/Tamagotchi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A Tamagotchi in Python and Tkinter. Give it a name, feed it, play with it, teach
it words. Leave it alone and it dies.

![Three pets: a cat that is fine, a dog that could eat, and a rabbit that is hungry](.github/pets.png)

```bash
python main.py
```

It needs Python 3.11 or later and nothing else. Tkinter comes with Python; on
Debian and Ubuntu it is a package of its own, `python3-tk`.

## The rules

- Every thirty seconds it gets a bit hungrier and a bit more bored, with the
  window open or closed. A new pet lasts about twelve minutes without food.
- When you come back it has lived through the time you were away, but no more than
  ten minutes of it. After a week it is starving, not dead.
- Playing makes it hungry. Playing with an empty stomach kills it.
- It says the words you taught it, when you talk to it.
- Cats, dogs and rabbits have ears of their own. A *gato* gets the ears of a cat.

It is saved in `pet.json`, next to the program. **New pet…** keeps the old one in
`pet.previous.json`, and the naming screen can bring it back.

## How it is put together

```text
pet.py        the rules, the clock and the save file. It knows nothing of windows
face.py       draws it
main.py       the window
test_pet.py   the rules, tested without opening one: pip install pytest && pytest
```

The first version, from February 2025, was one file with the rules inside the
buttons. It is still in the history.

MIT © [Rodrigo Figueiredo](https://rodrigofigueiredo.dev)
