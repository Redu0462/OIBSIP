from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

import bmi_db
from bmi_calculator import calculate_bmi, classify_bmi

CATEGORY_COLORS = {
    "Underweight": "#1e88e5",   # blue
    "Normal": "#2e7d32",        # green
    "Overweight": "#ef6c00",    # orange
    "Obese": "#c62828",         # red
}


def parse_positive(text, field_name):
    """Turn text into a float greater than 0, or raise ValueError with a clear message."""
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{field_name} must be a number, for example 70 or 1.75.")
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    if field_name == "Height" and value > 3:
        raise ValueError("Enter height in meters, for example 1.75.")
    return value
BAR_MIN, BAR_MAX, BAR_WIDTH = 10, 40, 300
SEGMENTS = [
    (10, 18.5, "#1e88e5"),   # underweight
    (18.5, 25, "#2e7d32"),   # normal
    (25, 30, "#ef6c00"),     # overweight
    (30, 40, "#c62828"),     # obese
]


def x_for(bmi):
    """Convert a BMI value into a horizontal position on the bar."""
    bmi = max(BAR_MIN, min(BAR_MAX, bmi))
    return (bmi - BAR_MIN) / (BAR_MAX - BAR_MIN) * BAR_WIDTH


def draw_scale(canvas, bmi=None):
    canvas.delete("all")
    for start, end, color in SEGMENTS:
        canvas.create_rectangle(x_for(start), 10, x_for(end), 30, fill=color, outline="")
    if bmi is not None:
        x = x_for(bmi)
        canvas.create_polygon(x - 6, 0, x + 6, 0, x, 10, fill="black")
def show_trend_window(parent, name, records):
    """Open a new window with a line chart of BMI over time."""
    win = tk.Toplevel(parent)
    win.title(f"BMI trend: {name}")

    dates = [r[0] for r in records]
    values = [r[1] for r in records]

    fig = Figure(figsize=(6, 3.8), dpi=100)
    ax = fig.add_subplot(111)
    ax.axhspan(18.5, 25, color="#2e7d32", alpha=0.12, label="Normal range")
    ax.plot(range(len(values)), values, marker="o", color="#1565c0")
    ax.set_xticks(range(len(values)))
    ax.set_xticklabels(dates, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("BMI")
    ax.set_title(f"BMI over time: {name}")
    ax.legend(loc="upper left")
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=win)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)
def main():
    root = tk.Tk()
    root.title("BMI Calculator")
    root.resizable(False, False)
    ttk.Style().theme_use("clam")

    try:
        bmi_db.init_db()
    except sqlite3.Error as e:
        messagebox.showerror("Database error", f"Could not open the database:\n{e}")

    name_var = tk.StringVar()
    weight_var = tk.StringVar()
    height_var = tk.StringVar()
    result_var = tk.StringVar()
    status_var = tk.StringVar()

    def on_calculate():
        name = name_var.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Please enter a name.")
            return
        try:
            weight = parse_positive(weight_var.get(), "Weight")
            height = parse_positive(height_var.get(), "Height")
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))
            return
    def on_show_trend():
        name = name_var.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Choose or type a name first.")
            return
        try:
            records = bmi_db.get_records(name)
        except sqlite3.Error as e:
            messagebox.showerror("Database error", f"Could not read records:\n{e}")
            return
        if not records:
            messagebox.showinfo("No data", f"No records saved for {name} yet.")
            return
        show_trend_window(root, name, records)
        raw_bmi = calculate_bmi(weight, height)
        category = classify_bmi(raw_bmi)      # classify the exact value
        bmi = round(raw_bmi, 2)               # round only for display and saving

        result_var.set(f"BMI {bmi:.2f}: {category}")
        result_label.config(fg=CATEGORY_COLORS.get(category, "black"))
        draw_scale(scale, bmi)

        try:
            bmi_db.add_record(name, weight, height, bmi, category)
            name_box["values"] = bmi_db.get_names()
            status_var.set(f"Saved for {name}")
        except sqlite3.Error as e:
            messagebox.showerror("Database error", f"Could not save the record:\n{e}")

    # ---- layout ----
    frame = ttk.Frame(root, padding=15)
    frame.grid()

    ttk.Label(frame, text="Name:").grid(row=0, column=0, sticky="w", pady=3)
    name_box = ttk.Combobox(frame, textvariable=name_var, width=22)
    try:
        name_box["values"] = bmi_db.get_names()
    except sqlite3.Error:
        pass
    name_box.grid(row=0, column=1, pady=3)

    ttk.Label(frame, text="Weight (kg):").grid(row=1, column=0, sticky="w", pady=3)
    ttk.Entry(frame, textvariable=weight_var, width=25).grid(row=1, column=1, pady=3)

    ttk.Label(frame, text="Height (m):").grid(row=2, column=0, sticky="w", pady=3)
    ttk.Entry(frame, textvariable=height_var, width=25).grid(row=2, column=1, pady=3)

    ttk.Button(frame, text="Calculate", command=on_calculate).grid(row=3, column=0, columnspan=2, pady=10)

    result_label = tk.Label(frame, textvariable=result_var, font=("Segoe UI", 14, "bold"))
    result_label.grid(row=4, column=0, columnspan=2)
    ttk.Label(frame, textvariable=status_var).grid(row=5, column=0, columnspan=2)

    scale = tk.Canvas(frame, width=BAR_WIDTH, height=34, highlightthickness=0)
    scale.grid(row=6, column=0, columnspan=2, pady=8)
    draw_scale(scale)
    ttk.Button(frame, text="Show trend", command=on_show_trend).grid(row=7, column=0, columnspan=2, pady=(0, 5))
    root.bind("<Return>", lambda event: on_calculate())

    root.mainloop()


if __name__ == "__main__":
    main()