# utils.py
import tkinter as tk
from tkinter import messagebox
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

def _infer_time_col(col_map):
    """Infer the time column from column map."""
    for key in ["time", "t"]:
        if key in col_map:
            return col_map[key]
    return None

def _infer_thrust_cols(columns):
    """Infer thrust columns."""
    return [col for col in columns if "thrust" in col.lower()]

def _infer_chamber_col(columns):
    """Infer chamber pressure column."""
    for col in columns:
        if "chamber" in col.lower() and "press" in col.lower():
            return col
    return None

def _infer_weight_cols(columns):
    """Infer fuel and oxidizer weight columns."""
    fuel_col = None
    oxidizer_col = None
    for col in columns:
        if "fuel" in col.lower() and "weight" in col.lower():
            fuel_col = col
        if ("ox" in col.lower() or "oxidizer" in col.lower()) and "weight" in col.lower():
            oxidizer_col = col
    return fuel_col, oxidizer_col

def infer_columns(app):
    """Infer basic columns in the loaded CSV, prompt if missing."""
    ctx = app.ctx
    df = ctx.df
    columns = list(df.columns)
    lower_cols = [c.lower().strip() for c in columns]
    col_map = dict(zip(lower_cols, columns))

    ctx.time_col = _infer_time_col(col_map)
    ctx.thrust_cols = _infer_thrust_cols(columns)
    ctx.chamber_col = _infer_chamber_col(columns)
    ctx.fuel_col, ctx.oxidizer_col = _infer_weight_cols(columns)

    if ctx.time_col is None or not ctx.thrust_cols:
        manual_column_selection(app, columns)

def _create_scrollable_frame(parent):
    """Helper to create a scrollable frame."""
    canvas = tk.Canvas(parent)
    scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    return canvas, scrollable_frame

def manual_column_selection(app, columns):
    """Prompt the user to manually select columns with a scrollable interface."""
    ctx = app.ctx
    small_font = ("Arial", 12)

    def set_columns():
        ctx.time_col = time_var.get()
        ctx.thrust_cols = [col for col, var in thrust_vars.items() if var.get()]
        ctx.chamber_col = chamber_var.get()
        ctx.fuel_col = fuel_var.get()
        ctx.oxidizer_col = oxidizer_var.get()
        win.destroy()

    win = tk.Toplevel(app)
    win.title("Select Columns")
    win.geometry("600x700")

    main_frame = tk.Frame(win)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    canvas, scrollable_frame = _create_scrollable_frame(main_frame)

    # UI Construction
    def add_dropdown(label_text, var, options, empty_option=False):
        tk.Label(scrollable_frame, text=label_text, font=small_font).pack(anchor="w", pady=(10, 2))
        args = [scrollable_frame, var]
        if empty_option:
            args.append("")
        args.extend(options)
        menu = tk.OptionMenu(*args)
        menu.config(font=small_font)
        menu.pack(fill=tk.X, pady=(0, 10))

    # Time column
    time_var = tk.StringVar(value=ctx.time_col or columns[0])
    add_dropdown("Time column:", time_var, columns)

    # Thrust columns
    thrust_frame = tk.LabelFrame(scrollable_frame, text="Thrust columns (select all that apply):", font=small_font)
    thrust_frame.pack(fill=tk.X, pady=10)
    thrust_vars = {c: tk.BooleanVar(value=c in ctx.thrust_cols) for c in columns}
    for c, var in thrust_vars.items():
        tk.Checkbutton(thrust_frame, text=c, variable=var, font=("Arial", 10)).pack(anchor="w")

    # Other columns
    chamber_var = tk.StringVar(value=ctx.chamber_col or columns[0])
    add_dropdown("Chamber pressure column:", chamber_var, columns)

    fuel_var = tk.StringVar(value=ctx.fuel_col or "")
    add_dropdown("Fuel weight column:", fuel_var, columns, empty_option=True)

    oxidizer_var = tk.StringVar(value=ctx.oxidizer_col or "")
    add_dropdown("Oxidizer weight column:", oxidizer_var, columns, empty_option=True)
    
    def on_close():
        canvas.unbind_all("<MouseWheel>")
        win.destroy()

    button_frame = tk.Frame(win)
    button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
    tk.Button(button_frame, text="Confirm", command=set_columns, font=("Arial", 14, "bold"), 
              bg="#4CAF50", fg="white", height=2).pack(fill=tk.X, padx=20)
    
    win.protocol("WM_DELETE_WINDOW", on_close)
    win.transient(app)
    win.grab_set()
    app.wait_window(win)

def _get_data_mask(app, time, thrust_total, target_thrust):
    """Determine the data mask based on splice settings or thrust threshold."""
    use_custom_splice = hasattr(app, "custom_splice_var") and app.custom_splice_var.get()

    if use_custom_splice and hasattr(app, "custom_splice_start") and hasattr(app, "custom_splice_end"):
        try:
            t_start = float(app.custom_splice_start.get())
            t_end = float(app.custom_splice_end.get())
            return (time >= t_start) & (time <= t_end)
        except ValueError:
            return None

    lower, upper = 0.5 * target_thrust, 1.5 * target_thrust
    return (thrust_total >= lower) & (thrust_total <= upper)

def compute_metrics(app, target_thrust):
    """Compute metrics like burn time, total impulse, and average thrust."""
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols:
        ctx.metrics = {"Error": "Missing data"}
        return

    time = ctx.df[ctx.time_col].values
    thrust_total = ctx.df[ctx.thrust_cols].sum(axis=1).values

    mask = _get_data_mask(app, time, thrust_total, target_thrust)

    if mask is None:
        ctx.metrics = {"Error": "Invalid custom splice time range."}
        ctx.data_mask = np.ones(len(ctx.df), dtype=bool)
        return

    if not np.any(mask):
        ctx.metrics = {"Error": "No data in selected window."}
        ctx.data_mask = np.ones(len(ctx.df), dtype=bool)
        return

    ctx.initial_mask = mask.copy()
    ctx.data_mask = mask

    t_slice = time[mask]
    thrust_slice = thrust_total[mask]
    burn_dur = t_slice[-1] - t_slice[0]
    total_impulse = float(np.trapz(thrust_slice, t_slice))

    # Calculate O/F ratio
    if ctx.fuel_col and ctx.oxidizer_col:
        fuel_w = ctx.df[ctx.fuel_col][mask].values
        ox_w = ctx.df[ctx.oxidizer_col][mask].values
        ctx.of_ratio = ox_w / (fuel_w + 1e-6)

    ctx.metrics = {
        "Burn Time (s)": f"{burn_dur:.3f}",
        "Total Impulse (lbf·s)": f"{total_impulse:.2f}",
    }

def apply_extra_data(app):
    """Expand the data mask to include extra data points."""
    ctx = app.ctx
    if ctx.initial_mask is None:
        return slice(None)
    mask = ctx.initial_mask.copy()

    # Find start and end indices efficiently
    where_mask = np.where(mask)[0]
    if len(where_mask) == 0:
        return mask

    start_idx = where_mask[0]
    end_idx = where_mask[-1]

    extra_frac = app.extra_data_slider.get() / 100
    extra_pts = max(1, int(len(mask) * extra_frac))

    start_idx = max(0, start_idx - extra_pts)
    end_idx = min(len(mask) - 1, end_idx + extra_pts)

    mask[start_idx:end_idx+1] = True
    return mask

def create_plot_window(app, title, x, y, xlab, ylab, legend, color, fit=None):
    """Create a generic plot window with optional fit line."""
    plot_win = tk.Toplevel(app)
    plot_win.title(title)
    plot_win.geometry("1200x900")
    fig, ax = plt.subplots(figsize=(12, 6), dpi=100)
    ax.plot(x, y, label=legend, color=color)
    if fit:
        m, b, lbl = fit
        ax.plot(x, m * x + b, linestyle="--", label=lbl, color="red")
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.set_title(title)
    ax.legend()
    canvas = FigureCanvasTkAgg(fig, master=plot_win)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    NavigationToolbar2Tk(canvas, plot_win).update()
