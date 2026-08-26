"""A virtual pet, in Tkinter.

    python main.py

Written in February 2025, revisited in August 2026. The rules live in
`pet.py`; this file is only the window. See the README for what was wrong.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from pet import MAX, Pet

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

# One tick per second. The number is here rather than buried in the call
# because it is the single knob that decides whether the game is tense or dull.
TICK_MS = 1000


def ask_for_pet() -> tuple[str, str] | None:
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

    win.wait_window()
    root.destroy()

    if not escolhido:
        return None
    return escolhido["name"], escolhido["type"]


def main() -> None:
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
            return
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
    for chave, rotulo in (("food", "Food"), ("excitement", "Excitement")):
        linha = ttk.Frame(window)
        linha.pack(fill="x", padx=14, pady=2)
        ttk.Label(linha, text=rotulo, width=11).pack(side="left")
        barra = ttk.Progressbar(linha, maximum=MAX, length=180)
        barra.pack(side="left")
        barras[chave] = barra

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
        if not pet.alive:
            for b in botoes:
                b.config(state=tk.DISABLED)
            teach_entry.config(state=tk.DISABLED)

    def acao(fn):
        def handler() -> None:
            diz(fn())
            refresh()
        return handler

    def teach() -> None:
        diz(pet.teach(teach_entry.get()))
        teach_entry.delete(0, tk.END)
        refresh()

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

    def tick() -> None:
        diz(pet.tick())
        refresh()
        if pet.alive:
            window.after(TICK_MS, tick)
        # Save on death too: without this, a pet that starved while you watched
        # would be alive again next launch, which quietly removes the only
        # consequence in the game.
        pet.save(SAVE)

    def sair() -> None:
        pet.save(SAVE)
        window.destroy()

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


if __name__ == "__main__":
    main()
