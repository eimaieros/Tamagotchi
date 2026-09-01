"""A virtual pet, in Tkinter.

    python main.py

Written in February 2025, revisited in August 2026. The rules live in
`pet.py`; this file is only the window. See the README for what was wrong.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Literal

from pet import MAX, TICK_SECONDS, Pet, archive_save, previous_save_path, restore_save

# Next to this file, not next to wherever you launched it from.
#
# THE BUG THIS FIXES. The original said `PhotoImage(file="tamagochi egg.png")`,
# which is resolved against the working directory. Run it from the repository
# root — the obvious thing to do — and Tkinter raised TclError before the
# window ever appeared. It only ever worked if you had first cd'd into the
# folder, which is exactly the state the author happens to be in and nobody
# else is.
EGG = Path(__file__).with_name("egg.png")

# Next to the script, for the same reason as the egg. A save file that lands in
# whatever directory you happened to launch from is a save file you lose.
SAVE = Path(__file__).with_name("pet.json")

TICK_MS = int(TICK_SECONDS * 1000)


def ask_for_pet() -> tuple[str, str] | Literal["restore"] | None:
    """The naming screen. Returns None if the window is closed."""
    root = tk.Tk()
    root.withdraw()

    win = tk.Toplevel(root)
    win.title("Create your pet")
    win.resizable(False, False)

    if EGG.exists():
        egg = tk.PhotoImage(file=str(EGG))
        label = tk.Label(win, image=egg)
        label.image = egg          # keep a reference or it is garbage collected
        label.grid(row=0, column=0, columnspan=2, pady=10)

    ttk.Label(win, text="Name:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
    name_entry = ttk.Entry(win)
    name_entry.grid(row=1, column=1, padx=6, pady=6)
    name_entry.focus_set()

    ttk.Label(win, text="Kind:").grid(row=2, column=0, padx=6, pady=6, sticky="e")
    type_entry = ttk.Entry(win)
    type_entry.grid(row=2, column=1, padx=6, pady=6)

    aviso = ttk.Label(win, text="", foreground="#b00")
    aviso.grid(row=3, column=0, columnspan=2)

    escolhido: dict[str, str] = {}

    def submit() -> None:
        nome, tipo = name_entry.get().strip(), type_entry.get().strip()
        # The original just did nothing when a field was empty — the button
        # appeared broken. Say why.
        if not nome or not tipo:
            aviso.config(text="Both fields, please.")
            return
        escolhido["name"], escolhido["type"] = nome, tipo
        win.destroy()

    botao = ttk.Button(win, text="Create pet", command=submit)
    botao.grid(row=4, column=0, columnspan=2, pady=10)
    win.bind("<Return>", lambda _e: submit())   # enter should work in a form

    previous = Pet.load(previous_save_path(SAVE))
    if previous is not None:
        def restore() -> None:
            try:
                restored = restore_save(SAVE)
            except OSError as exc:
                aviso.config(text=f"Could not restore: {exc}")
                return
            if not restored:
                aviso.config(text="The previous save is no longer readable.")
                return
            escolhido["restore"] = "yes"
            win.destroy()

        ttk.Button(
            win,
            text=f"Restore {previous.name}",
            command=restore,
        ).grid(row=5, column=0, columnspan=2, pady=(0, 10))

    win.wait_window()
    root.destroy()

    if not escolhido:
        return None
    if escolhido.get("restore"):
        return "restore"
    return escolhido["name"], escolhido["type"]


def run_once() -> bool:
    """Resume the pet if there is one, otherwise ask for a new one.

    THE FEATURE THIS ADDS, AND WHY IT IS NOT DECORATION.

    Closing the window used to delete the pet. That sounds like a missing
    convenience and is actually the whole toy: a Tamagotchi is a thing that
    keeps existing while you are not looking, and neglect is the only stake it
    has. If the state dies with the process then leaving is free, and a game
    where leaving is free is a menu with a picture on it.
    """
    pet = Pet.load(SAVE)

    ausente = 0
    if pet is not None:
        ausente = pet.catch_up()

    if pet is None:
        escolha = ask_for_pet()
        if escolha is None:
            return False
        if escolha == "restore":
            pet = Pet.load(SAVE)
            if pet is None:  # file changed between validation and load
                return True
            ausente = pet.catch_up()
        else:
            nome, tipo = escolha
            pet = Pet(name=nome, animal_type=tipo)
            pet.save(SAVE)

    window = tk.Tk()
    window.title(f"{pet.name} the {pet.animal_type}")
    ttk.Style().theme_use("clam")

    ttk.Label(window, text=f"{pet.name} — {pet.animal_type}",
              font=("TkDefaultFont", 12, "bold")).pack(pady=(10, 4))

    mood_label = ttk.Label(window)
    mood_label.pack()

    # Bars rather than numbers. "Food: 43" is a value; a bar is a state you can
    # read without counting, which is what you want from something that changes
    # while you are looking at it.
    barras: dict[str, ttk.Progressbar] = {}
    bar_labels: dict[str, ttk.Label] = {}
    for chave, rotulo in (("food", "Food"), ("excitement", "Excitement")):
        linha = ttk.Frame(window)
        linha.pack(fill="x", padx=14, pady=2)
        label = ttk.Label(linha, text=rotulo, width=18)
        label.pack(side="left")
        barra = ttk.Progressbar(linha, maximum=MAX, length=180)
        barra.pack(side="left")
        barras[chave] = barra
        bar_labels[chave] = label

    speech = tk.Text(window, height=6, width=38, wrap=tk.WORD, state="disabled")
    speech.pack(padx=14, pady=10)

    def diz(texto: str | None) -> None:
        if not texto:
            return
        speech.config(state="normal")
        speech.insert(tk.END, texto + "\n")
        speech.see(tk.END)
        speech.config(state="disabled")

    def refresh() -> None:
        mood_label.config(text=f"Mood: {pet.mood()}")
        barras["food"]["value"] = pet.food
        barras["excitement"]["value"] = pet.excitement
        # The bars are quick to scan, but never make colour/length the only
        # way to know the state. Native text is readable by assistive tools.
        bar_labels["food"].config(text=f"Food: {pet.food} / {MAX}")
        bar_labels["excitement"].config(text=f"Excitement: {pet.excitement} / {MAX}")
        if not pet.alive:
            for b in botoes:
                b.config(state=tk.DISABLED)
            teach_entry.config(state=tk.DISABLED)

    def guardar() -> bool:
        try:
            pet.save(SAVE)
            return True
        except OSError as exc:
            diz(f"Could not save: {exc}")
            return False

    def acao(fn):
        def handler() -> None:
            diz(fn())
            refresh()
            guardar()
        return handler

    def teach() -> None:
        diz(pet.teach(teach_entry.get()))
        teach_entry.delete(0, tk.END)
        refresh()
        guardar()

    feed_b = ttk.Button(window, text="Feed", command=acao(pet.feed))
    feed_b.pack(pady=3)
    talk_b = ttk.Button(window, text="Talk", command=acao(pet.talk))
    talk_b.pack(pady=3)
    play_b = ttk.Button(window, text="Play", command=acao(pet.play))
    play_b.pack(pady=3)

    teach_frame = ttk.Frame(window)
    teach_frame.pack(pady=3)
    teach_entry = ttk.Entry(teach_frame, width=22)
    teach_entry.pack(side="left", padx=(0, 4))
    teach_b = ttk.Button(teach_frame, text="Teach", command=teach)
    teach_b.pack(side="left")
    teach_entry.bind("<Return>", lambda _e: teach())

    botoes = [feed_b, talk_b, play_b, teach_b]
    restart_requested = False

    def tick() -> None:
        diz(pet.tick())
        refresh()
        if pet.alive:
            window.after(TICK_MS, tick)
        # Save on death too: without this, a pet that starved while you watched
        # would be alive again next launch, which quietly removes the only
        # consequence in the game.
        guardar()

    def sair() -> None:
        if not guardar() and not messagebox.askyesno(
            "Quit without saving?",
            "The latest state could not be saved. Quit anyway?",
            parent=window,
        ):
            return
        window.destroy()

    def novo() -> None:
        nonlocal restart_requested
        if not messagebox.askyesno(
            "Start a new pet?",
            f"{pet.name} will be kept as pet.previous.json.",
            parent=window,
        ):
            return
        try:
            # Save the exact latest state before moving it out of the live slot.
            pet.save(SAVE)
            archive_save(SAVE)
        except OSError as exc:
            messagebox.showerror("Could not start over", str(exc), parent=window)
            return
        restart_requested = True
        window.destroy()

    ttk.Button(window, text="New pet…", command=novo).pack(pady=3)
    ttk.Button(window, text="Quit", command=sair).pack(pady=(3, 12))
    # The X button is not the Quit button, and most people use it.
    window.protocol("WM_DELETE_WINDOW", sair)

    # Say what happened while nobody was looking, rather than presenting a
    # starving animal with no explanation.
    if ausente:
        diz(f"You were away. {ausente} moment{'s' if ausente != 1 else ''} passed.")
        if not pet.alive:
            diz(f"{pet.name} did not make it.")

    refresh()
    window.after(TICK_MS, tick)
    window.mainloop()
    return restart_requested


def main() -> None:
    """Run as many pet lifetimes as the player asks for, without recursion."""
    while run_once():
        pass


if __name__ == "__main__":
    main()
