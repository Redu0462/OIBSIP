import secrets
import string
import tkinter as tk
from tkinter import ttk, messagebox

import pyperclip

MIN_LENGTH = 8
MAX_LENGTH = 64
AMBIGUOUS = "0O1lI"
HISTORY_SIZE = 5

BASE_SETS = {
    "Uppercase": string.ascii_uppercase,
    "Lowercase": string.ascii_lowercase,
    "Numbers": string.digits,
    "Symbols": string.punctuation,
}
STRENGTH_COLORS = {"Weak": "red", "Medium": "orange", "Strong": "green"}


def build_sets(selected_names, exclude_ambiguous):
    """Return the character sets for the chosen types."""
    sets = []
    for name in selected_names:
        chars = BASE_SETS[name]
        if exclude_ambiguous:
            chars = "".join(c for c in chars if c not in AMBIGUOUS)
        sets.append(chars)
    return sets


def generate_password(length, chosen_sets):
    """One guaranteed character per type, fill the rest, shuffle."""
    password = [secrets.choice(chars) for chars in chosen_sets]
    pool = "".join(chosen_sets)
    password += [secrets.choice(pool) for _ in range(length - len(password))]
    secrets.SystemRandom().shuffle(password)
    return "".join(password)


def strength(length, num_types):
    """Score from length and variety, then map the score to a label."""
    score = 0
    if length >= 12:
        score += 1
    if length >= 16:
        score += 1
    if num_types >= 3:
        score += 1
    if num_types == 4:
        score += 1

    if score >= 3:
        return "Strong"
    if score >= 2:
        return "Medium"
    return "Weak"



def main():
    root = tk.Tk()
    root.title("Password Generator")
    root.resizable(False, False)

    length_var = tk.IntVar(value=12)
    type_vars = {name: tk.BooleanVar(value=True) for name in BASE_SETS}
    ambiguous_var = tk.BooleanVar(value=False)
    password_var = tk.StringVar()
    strength_var = tk.StringVar()
    history = []

    def on_generate():
        try:
            length = length_var.get()
        except tk.TclError:
            messagebox.showerror("Invalid length", "Length must be a whole number.")
            return
        if not MIN_LENGTH <= length <= MAX_LENGTH:
            messagebox.showerror("Invalid length", f"Length must be {MIN_LENGTH}-{MAX_LENGTH}.")
            return

        selected = [name for name, var in type_vars.items() if var.get()]
        if len(selected) < 2:
            messagebox.showwarning("Not enough types", "Select at least 2 character types.")
            return

        password = generate_password(length, build_sets(selected, ambiguous_var.get()))
        password_var.set(password)

        label = strength(length, len(selected))
        strength_var.set(label)
        strength_label.config(fg=STRENGTH_COLORS.get(label, "black"))

        history.append(password)
        if len(history) > HISTORY_SIZE:
            history.pop(0)                  # drop the oldest
        history_box.delete(0, tk.END)       # clear the list box
        for item in reversed(history):      # newest on top
            history_box.insert(tk.END, item)
        try:
            pyperclip.copy(password)
            status_var.set("Copied to clipboard")
        except pyperclip.PyperclipException:
            status_var.set("Could not access the clipboard")

    # ---- layout ----
    frame = ttk.Frame(root, padding=15)
    frame.grid()

    ttk.Label(frame, text="Length:").grid(row=0, column=0, sticky="w")
    ttk.Spinbox(frame, from_=MIN_LENGTH, to=MAX_LENGTH, textvariable=length_var, width=5).grid(row=0, column=1, sticky="w")

    for i, name in enumerate(BASE_SETS, start=1):
        ttk.Checkbutton(frame, text=name, variable=type_vars[name]).grid(row=i, column=0, columnspan=2, sticky="w")

    ttk.Checkbutton(frame, text="Exclude ambiguous (0 O 1 l I)", variable=ambiguous_var).grid(row=5, column=0, columnspan=2, sticky="w")

    ttk.Button(frame, text="Generate", command=on_generate).grid(row=6, column=0, columnspan=2, pady=10)

    ttk.Entry(frame, textvariable=password_var, width=40, state="readonly").grid(row=7, column=0, columnspan=2)
    strength_label = tk.Label(frame, textvariable=strength_var, font=("Segoe UI", 11, "bold"))
    strength_label.grid(row=8, column=0, columnspan=2)
    status_var = tk.StringVar()
    ttk.Label(frame, textvariable=status_var).grid(row=9, column=0, columnspan=2)

    ttk.Label(frame, text="Last 5 (this session only):").grid(row=10, column=0, columnspan=2, sticky="w", pady=(10, 0))
    history_box = tk.Listbox(frame, height=HISTORY_SIZE, width=40)
    history_box.grid(row=11, column=0, columnspan=2)

    root.mainloop()


if __name__ == "__main__":
    main()