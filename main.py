"""A virtual pet, in Tkinter.

    python main.py"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Literal

from face import Face
from pet import MAX, TICK_SECONDS, Pet, archive_save, previous_save_path, restore_save

# Next to this file, wherever it is run from.
EGG = Path(__file__).with_name("egg.png")
SAVE = Path(__file__).with_name("pet.json")

TICK_MS = int(TICK_SECONDS * 1000)


def ask_for_pet() -> tuple[str, str] | Literal["restore"] | None:
    """The naming screen. None if the window is closed."""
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

    notice = ttk.Label(win, text="", foreground="#b00")
    notice.grid(row=3, column=0, columnspan=2)

    chosen: dict[str, str] = {}

    def submit() -> None:
        name, kind = name_entry.get().strip(), type_entry.get().strip()
        if not name or not kind:
            notice.config(text="Both fields, please.")
            return
        chosen["name"], chosen["type"] = name, kind
        win.destroy()

    create = ttk.Button(win, text="Create pet", command=submit)
    create.grid(row=4, column=0, columnspan=2, pady=10)
    win.bind("<Return>", lambda _e: submit())

    previous = Pet.load(previous_save_path(SAVE))
    if previous is not None:
        def restore() -> None:
            try:
                restored = restore_save(SAVE)
            except OSError as exc:
                notice.config(text=f"Could not restore: {exc}")
                return
            if not restored:
                notice.config(text="The previous save is no longer readable.")
                return
            chosen["restore"] = "yes"
            win.destroy()

        ttk.Button(
            win,
            text=f"Restore {previous.name}",
            command=restore,
        ).grid(row=5, column=0, columnspan=2, pady=(0, 10))

    win.wait_window()
    root.destroy()

    if not chosen:
        return None
    if chosen.get("restore"):
        return "restore"
    return chosen["name"], chosen["type"]


def run_once() -> bool:
    """One pet, from the save file or from the naming screen. True to start another."""
    pet = Pet.load(SAVE)

    missed = 0
    if pet is not None:
        missed = pet.catch_up()

    if pet is None:
        choice = ask_for_pet()
        if choice is None:
            return False
        if choice == "restore":
            pet = Pet.load(SAVE)
            if pet is None:
                return True
            missed = pet.catch_up()
        else:
            name, kind = choice
            pet = Pet(name=name, animal_type=kind)
            pet.save(SAVE)

    window = tk.Tk()
    window.title(f"{pet.name} the {pet.animal_type}")
    ttk.Style().theme_use("clam")

    # On more lines if it has to, or a long name makes a window wider than the screen.
    ttk.Label(window, text=f"{pet.name} — {pet.animal_type}", wraplength=330, justify="center",
              font=("TkDefaultFont", 12, "bold")).pack(padx=14, pady=(10, 4))

    face = Face(window, pet)
    face.canvas.pack()

    mood_label = ttk.Label(window)
    mood_label.pack()

    bars: dict[str, ttk.Progressbar] = {}
    bar_labels: dict[str, ttk.Label] = {}
    for key, title in (("food", "Food"), ("excitement", "Excitement")):
        row = ttk.Frame(window)
        row.pack(fill="x", padx=14, pady=2)
        label = ttk.Label(row, text=title, width=18)
        label.pack(side="left")
        bar = ttk.Progressbar(row, maximum=MAX, length=180)
        bar.pack(side="left")
        bars[key] = bar
        bar_labels[key] = label

    speech = tk.Text(window, height=6, width=38, wrap=tk.WORD, state="disabled")
    speech.pack(padx=14, pady=10)

    def say(text: str | None) -> None:
        if not text:
            return
        speech.config(state="normal")
        speech.insert(tk.END, text + "\n")
        speech.see(tk.END)
        speech.config(state="disabled")

    def refresh() -> None:
        face.draw()
        mood_label.config(text=f"Mood: {pet.mood()}")
        bars["food"]["value"] = pet.food
        bars["excitement"]["value"] = pet.excitement
        # In words too: a screen reader can't read a bar.
        bar_labels["food"].config(text=f"Food: {pet.food} / {MAX}")
        bar_labels["excitement"].config(text=f"Excitement: {pet.excitement} / {MAX}")
        if not pet.alive:
            for b in buttons:
                b.config(state=tk.DISABLED)
            teach_entry.config(state=tk.DISABLED)

    def store() -> bool:
        try:
            pet.save(SAVE)
            return True
        except OSError as exc:
            say(f"Could not save: {exc}")
            return False

    def action(fn):
        def handler() -> None:
            say(fn())
            refresh()
            store()
        return handler

    def teach() -> None:
        say(pet.teach(teach_entry.get()))
        teach_entry.delete(0, tk.END)
        refresh()
        store()

    feed_b = ttk.Button(window, text="Feed", command=action(pet.feed))
    feed_b.pack(pady=3)
    talk_b = ttk.Button(window, text="Talk", command=action(pet.talk))
    talk_b.pack(pady=3)
    play_b = ttk.Button(window, text="Play", command=action(pet.play))
    play_b.pack(pady=3)

    teach_frame = ttk.Frame(window)
    teach_frame.pack(pady=3)
    teach_entry = ttk.Entry(teach_frame, width=22)
    teach_entry.pack(side="left", padx=(0, 4))
    teach_b = ttk.Button(teach_frame, text="Teach", command=teach)
    teach_b.pack(side="left")
    teach_entry.bind("<Return>", lambda _e: teach())

    buttons = [feed_b, talk_b, play_b, teach_b]
    restart_requested = False

    def tick() -> None:
        say(pet.tick())
        refresh()
        if pet.alive:
            window.after(TICK_MS, tick)
        store()  # dead as well, or it would be alive again next time

    def leave() -> None:
        if not store() and not messagebox.askyesno(
            "Quit without saving?",
            "The latest state could not be saved. Quit anyway?",
            parent=window,
        ):
            return
        window.destroy()

    def start_over() -> None:
        nonlocal restart_requested
        if not messagebox.askyesno(
            "Start a new pet?",
            f"{pet.name} will be kept as pet.previous.json.",
            parent=window,
        ):
            return
        try:
            pet.save(SAVE)
            archive_save(SAVE)
        except OSError as exc:
            messagebox.showerror("Could not start over", str(exc), parent=window)
            return
        restart_requested = True
        window.destroy()

    ttk.Button(window, text="New pet…", command=start_over).pack(pady=3)
    ttk.Button(window, text="Quit", command=leave).pack(pady=(3, 12))
    window.protocol("WM_DELETE_WINDOW", leave)

    if missed:
        say(f"You were away. {missed} moment{'s' if missed != 1 else ''} passed.")
        if not pet.alive:
            say(f"{pet.name} did not make it.")

    refresh()
    window.after(TICK_MS, tick)
    window.mainloop()
    return restart_requested


def main() -> None:
    """A pet, and another for as long as somebody asks for one."""
    while run_once():
        pass


if __name__ == "__main__":
    main()
