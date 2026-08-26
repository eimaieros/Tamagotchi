"""Tests for the pet.

    pip install pytest && pytest -q

No Tkinter here, and that is the point: with the rules pulled out of the button
handlers they are ordinary functions, and every one of these could only have
been checked by clicking before.
"""

import pytest

from pet import MAX, WARNING, Pet


@pytest.fixture
def pet():
    return Pet(name="Bolinha", animal_type="dog")


# ── the bug that made the toy work against the player ────────────────────────

def test_talking_cheers_the_pet_up(pet):
    """The original subtracted excitement here.

    Talking to your pet made it less excited, nothing in the interface said so,
    and a player doing the obviously friendly thing was quietly punished.
    """
    antes = pet.excitement
    pet.talk()
    assert pet.excitement > antes


def test_talking_says_something_it_knows(pet):
    assert pet.talk() in pet.vocab


# ── the toy has to have a clock, or it is a menu ─────────────────────────────

def test_time_passing_costs_something(pet):
    fome, animo = pet.food, pet.excitement
    pet.tick()
    assert pet.food < fome
    assert pet.excitement < animo


def test_a_neglected_pet_eventually_dies(pet):
    for _ in range(200):
        pet.tick()
    assert not pet.alive
    assert pet.mood() == "Deceased"


def test_a_fed_pet_survives_the_same_time(pet):
    for i in range(200):
        pet.tick()
        if i % 3 == 0:
            pet.feed()
    assert pet.alive


def test_a_dead_pet_stops_ticking(pet):
    pet.food = 0
    pet.tick()
    assert not pet.alive
    assert pet.tick() is None


# ── teaching ─────────────────────────────────────────────────────────────────

def test_an_empty_word_is_not_taught(pet):
    """The original appended it, and the pet later 'said' nothing at all."""
    antes = list(pet.vocab)
    pet.teach("   ")
    assert pet.vocab == antes


def test_the_same_word_is_not_taught_twice(pet):
    pet.teach("biscoito")
    pet.teach("biscoito")
    assert pet.vocab.count("biscoito") == 1


def test_a_taught_word_can_be_said(pet):
    pet.teach("biscoito")
    ditas = {pet.talk() for _ in range(200)}
    assert "biscoito" in ditas


# ── the bounds hold ──────────────────────────────────────────────────────────

def test_feeding_never_exceeds_the_maximum(pet):
    for _ in range(50):
        pet.feed()
    assert pet.food == MAX


def test_playing_never_exceeds_the_maximum(pet):
    pet.food = MAX
    for _ in range(50):
        pet.feed()
        pet.play()
    assert pet.excitement <= MAX


def test_nothing_ever_goes_negative(pet):
    for _ in range(500):
        pet.play()
        pet.tick()
    assert pet.food >= 0
    assert pet.excitement >= 0


# ── death is final ───────────────────────────────────────────────────────────

def test_playing_on_an_empty_stomach_is_fatal(pet):
    pet.food = 5
    pet.play()
    assert not pet.alive


def test_a_dead_pet_cannot_be_revived(pet):
    pet.food = 5
    pet.play()
    assert not pet.alive
    pet.feed()
    pet.play()
    pet.teach("ola")
    assert not pet.alive


# ── mood reports what a player would expect ──────────────────────────────────

@pytest.mark.parametrize("fome,animo,esperado", [
    (50, 50, "Happy"),
    (WARNING - 1, 50, "Unhappy"),
    (50, WARNING - 1, "Unhappy"),
    (MAX, MAX, "Happy"),
])
def test_mood(pet, fome, animo, esperado):
    pet.food, pet.excitement = fome, animo
    assert pet.mood() == esperado


def test_two_pets_do_not_share_a_vocabulary():
    """A mutable default would have made `vocab` shared between every pet.

    `field(default_factory=...)` is why they don't. It is the single most
    common way to get this wrong in Python and it costs one line to avoid.
    """
    a, b = Pet("A", "dog"), Pet("B", "cat")
    a.teach("so-do-a")
    assert "so-do-a" not in b.vocab
