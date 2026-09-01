"""Tests for the pet.

    pip install pytest && pytest -q

No Tkinter here, and that is the point: with the rules pulled out of the button
handlers they are ordinary functions, and every one of these could only have
been checked by clicking before.
"""

import math

import pytest

from pet import (
    MAX, WARNING, Pet, MAX_AWAY_SECONDS, MAX_AWAY_TICKS, TICK_SECONDS,
    archive_save, restore_save,
)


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


# ── surviving the window ─────────────────────────────────────────────────────

def test_a_pet_survives_a_round_trip(tmp_path):
    """The point of the whole feature: it is still there next time."""
    p = Pet(name="Bolota", animal_type="cat")
    p.teach("olá")
    p.food = 71
    p.excitement = 33
    ficheiro = tmp_path / "pet.json"
    p.save(ficheiro)

    voltou = Pet.load(ficheiro)
    assert voltou is not None
    assert voltou.name == "Bolota"
    assert voltou.animal_type == "cat"
    assert voltou.food == 71
    assert voltou.excitement == 33
    assert "olá" in voltou.vocab


def test_no_save_file_is_not_an_error(tmp_path):
    # A first launch and a deleted save look identical, and both mean "ask for
    # a new pet", not "crash".
    assert Pet.load(tmp_path / "nao-existe.json") is None


def test_a_corrupt_save_sends_you_to_the_naming_screen(tmp_path):
    ficheiro = tmp_path / "pet.json"
    ficheiro.write_text("{ this is not json", encoding="utf-8")
    assert Pet.load(ficheiro) is None


def test_a_save_that_is_not_an_object_is_refused(tmp_path):
    ficheiro = tmp_path / "pet.json"
    ficheiro.write_text('["a", "list"]', encoding="utf-8")
    assert Pet.load(ficheiro) is None


def test_a_hand_edited_save_cannot_make_an_impossible_pet():
    """Every field is clamped rather than believed.

    A save file is just a file: hand-editable, half-written by a machine that
    lost power, or left by an older version with a different shape. A Pet built
    from nonsense fails somewhere far away from the nonsense that caused it.
    """
    p = Pet.from_dict({
        "name": "",
        "animal_type": None,
        "food": 999,
        "excitement": -50,
        "vocab": ["", "   ", "real"],
        "last_seen": "ontem",
    })
    assert p.name == "Nameless"
    assert p.animal_type == "creature"
    assert p.food == MAX
    assert p.excitement == 0
    assert p.vocab == ["real"], "the empty-string bug has a second door"
    assert isinstance(p.last_seen, float)


def test_an_empty_vocab_falls_back_to_the_greetings():
    # talk() picks at random from vocab. An empty list is an IndexError the
    # first time someone presses Talk.
    p = Pet.from_dict({"name": "x", "animal_type": "y", "vocab": []})
    assert p.vocab


def test_loaded_vocabulary_is_trimmed_and_deduplicated():
    p = Pet.from_dict({
        "name": "x", "animal_type": "y", "vocab": [" olá ", "olá", "  "]
    })
    assert p.vocab == ["olá"]


def test_non_finite_save_numbers_fall_back_to_safe_values():
    p = Pet.from_dict({
        "name": "x",
        "animal_type": "y",
        "food": float("nan"),
        "excitement": float("inf"),
        "last_seen": float("nan"),
    })
    assert p.food == 50
    assert p.excitement == 50
    assert math.isfinite(p.last_seen)


def test_text_false_in_a_save_is_not_treated_as_boolean_false():
    # bool("false") is True. A hand-edited string must not silently change
    # the pet's life/death state in either direction.
    assert Pet.from_dict({"name": "x", "animal_type": "y", "alive": "false"}).alive is True


def test_saving_is_atomic(tmp_path):
    """Write-then-rename, so a crash mid-save cannot destroy a good file."""
    ficheiro = tmp_path / "pet.json"
    Pet(name="A", animal_type="dog").save(ficheiro)
    assert ficheiro.exists()
    assert not (tmp_path / "pet.json.tmp").exists(), "temp file left behind"

    # Overwriting keeps exactly one file.
    Pet(name="B", animal_type="cat").save(ficheiro)
    assert [f.name for f in tmp_path.iterdir()] == ["pet.json"]
    assert Pet.load(ficheiro).name == "B"


# ── the time you were away ───────────────────────────────────────────────────

def test_being_away_costs_something():
    """Restoring the numbers untouched would remove the only stake in the game.

    A pet that cannot be neglected cannot be cared for either.
    """
    p = Pet(name="x", animal_type="y", food=60, excitement=60)
    p.last_seen = 0.0
    ticks = p.catch_up(now=10 * TICK_SECONDS)
    assert ticks == 10
    assert p.food == 40, "2 per tick"
    assert p.excitement == 50


def test_a_long_absence_is_capped():
    """A weekend away should be survivable.

    Without a ceiling, closing the window on Friday and opening it on Monday
    is not a game, it is a bereavement — the pet is dead before the first frame
    and there was never anything anyone could have done.
    """
    p = Pet(name="x", animal_type="y")
    p.last_seen = 0.0
    ticks = p.catch_up(now=MAX_AWAY_SECONDS * 10)
    assert ticks == MAX_AWAY_TICKS
    assert p.alive is True
    assert p.food == 10, "long absence is urgent, not a dead-on-arrival screen"


def test_it_reports_the_capped_consequence_not_the_elapsed_weekend():
    """The count is ticks APPLIED, not ticks elapsed.

    The first version returned elapsed ticks and could greet the player with an
    enormous count. The current cap reports the twenty state changes that were
    actually applied, which is the recoverable consequence the UI displays.
    """
    p = Pet(name="x", animal_type="y", food=50)
    p.last_seen = 0.0
    aplicados = p.catch_up(now=MAX_AWAY_SECONDS)
    assert p.alive is True
    assert aplicados == MAX_AWAY_TICKS


def test_a_clock_that_went_backwards_does_not_punish_anyone():
    # A timezone change, an NTP correction, or a hand-edited file. None of
    # those are the player's fault.
    p = Pet(name="x", animal_type="y", food=50)
    p.last_seen = 1000.0
    assert p.catch_up(now=500.0) == 0
    assert p.food == 50


def test_catching_up_stops_at_death_rather_than_looping():
    p = Pet(name="x", animal_type="y", food=4)
    p.last_seen = 0.0
    p.catch_up(now=10_000.0)
    assert p.alive is False
    assert p.food == 0


def test_a_dead_pet_stays_dead_across_a_save(tmp_path):
    # Without saving on death, a pet that starved while you watched would be
    # alive again next launch — which quietly removes the consequence.
    p = Pet(name="x", animal_type="y", food=2)
    p.tick()
    assert p.alive is False
    ficheiro = tmp_path / "pet.json"
    p.save(ficheiro)
    assert Pet.load(ficheiro).alive is False


# ── starting over without destroying the previous pet ──────────────────────

def test_archiving_no_save_is_a_no_op(tmp_path):
    assert archive_save(tmp_path / "pet.json") is None


def test_starting_over_keeps_the_previous_pet_recoverable(tmp_path):
    live = tmp_path / "pet.json"
    Pet(name="First", animal_type="cat").save(live)

    backup = archive_save(live)

    assert backup == tmp_path / "pet.previous.json"
    assert not live.exists()
    assert Pet.load(backup).name == "First"


def test_the_backup_means_the_immediately_previous_pet(tmp_path):
    live = tmp_path / "pet.json"
    Pet(name="First", animal_type="cat").save(live)
    archive_save(live)
    Pet(name="Second", animal_type="dog").save(live)

    backup = archive_save(live)

    assert Pet.load(backup).name == "Second"


def test_a_valid_previous_pet_can_be_restored(tmp_path):
    live = tmp_path / "pet.json"
    Pet(name="First", animal_type="cat").save(live)
    archive_save(live)

    assert restore_save(live) is True
    assert Pet.load(live).name == "First"
    assert not (tmp_path / "pet.previous.json").exists()


def test_a_corrupt_backup_never_overwrites_the_live_slot(tmp_path):
    live = tmp_path / "pet.json"
    live.write_text('{"recoverable": true}', encoding="utf-8")
    backup = tmp_path / "pet.previous.json"
    backup.write_text("not json", encoding="utf-8")

    assert restore_save(live) is False
    assert live.read_text(encoding="utf-8") == '{"recoverable": true}'
