# utils.py
import tkinter as tk
from tkinter import messagebox
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

def infer_columns(app):
    """Infer basic columns in the loaded CSV, prompt if missing."""
    ctx = app.ctx
    df = ctx.df
    columns = list(df.columns)

    # Map lowercase to original for exact matching if needed
    lower_cols = [c.lower().strip() for c in columns]
    col_map = dict(zip(lower_cols, columns))

    # Infer time column
    ctx.time_col = None
    for key in ["time", "t"]:
        if key in col_map:
            ctx.time_col = col_map[key]
            break

    # Infer thrust columns
    ctx.thrust_cols = [c for c in columns if "thrust" in c.lower()]

    # Infer other columns using helper
    ctx.chamber_col = next((c for c in columns if "chamber" in c.lower() and "press" in c.lower()), None)
    ctx.fuel_col = next((c for c in columns if "fuel" in c.lower() and "weight" in c.lower()), None)
    ctx.oxidizer_col = next((c for c in columns if ("ox" in c.lower() or "oxidizer" in c.lower()) and "weight" in c.lower()), None)

    # If required columns are missing, prompt the user for manual selection
    if ctx.time_col is None or not ctx.thrust_cols:
        manual_column_selection(app, columns)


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
    
    canvas = tk.Canvas(main_frame)
    scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas)
    
    scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # Helper to create sections
    def add_section(label_text, var, options):
        tk.Label(scrollable_frame, text=label_text, font=small_font).pack(anchor="w", pady=(10, 2))
        menu = tk.OptionMenu(scrollable_frame, var, *options)
        menu.config(font=small_font)
        menu.pack(fill=tk.X, pady=(0, 10))

    # Time column
    time_var = tk.StringVar(value=ctx.time_col or columns[0])
    add_section("Time column:", time_var, columns)

    # Thrust columns
    tk.Label(scrollable_frame, text="Thrust columns (select all that apply):", font=small_font).pack(anchor="w", pady=(10, 2))
    thrust_frame = tk.LabelFrame(scrollable_frame)
    thrust_frame.pack(fill=tk.X, pady=10)
    thrust_vars = {c: tk.BooleanVar(value=c in ctx.thrust_cols) for c in columns}
    for c, var in thrust_vars.items():
        tk.Checkbutton(thrust_frame, text=c, variable=var, font=("Arial", 10)).pack(anchor="w")

    # Other columns
    chamber_var = tk.StringVar(value=ctx.chamber_col or columns[0])
    add_section("Chamber pressure column:", chamber_var, columns)

    fuel_var = tk.StringVar(value=ctx.fuel_col or "")
    add_section("Fuel weight column:", fuel_var, [""] + columns)

    oxidizer_var = tk.StringVar(value=ctx.oxidizer_col or "")
    add_section("Oxidizer weight column:", oxidizer_var, [""] + columns)
    
    button_frame = tk.Frame(win)
    button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)
    tk.Button(button_frame, text="Confirm", command=set_columns, font=("Arial", 14, "bold"), 
              bg="#4CAF50", fg="white", height=2).pack(fill=tk.X, padx=20)
    
    win.transient(app)
    win.grab_set()
    app.wait_window(win)


def compute_metrics(app, target_thrust):
    """Compute metrics like burn time, total impulse, and average thrust."""
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols:
        ctx.metrics = {"Error": "Missing data"}
        return

    time = ctx.df[ctx.time_col].values
    thrust_total = ctx.df[ctx.thrust_cols].sum(axis=1).values

    mask = _calculate_mask(app, time, thrust_total, target_thrust)

    if not np.any(mask):
        ctx.metrics = {"Error": "No data in selected window."}
        ctx.data_mask = np.ones(len(ctx.df), dtype=bool)
        return

    ctx.initial_mask = mask.copy()
    ctx.data_mask = mask

    _calculate_and_store_metrics(ctx, time, thrust_total, mask)


def _calculate_mask(app, time, thrust_total, target_thrust):
    """Helper to calculate data mask based on splice options."""
    use_custom_splice = hasattr(app, "custom_splice_var") and app.custom_splice_var.get()

    if use_custom_splice:
        try:
            t_start = float(app.custom_splice_start.get())
            t_end = float(app.custom_splice_end.get())
            return (time >= t_start) & (time <= t_end)
        except (ValueError, AttributeError):
            pass # Fallback to default

    lower, upper = 0.5 * target_thrust, 1.5 * target_thrust
    return (thrust_total >= lower) & (thrust_total <= upper)


def _calculate_and_store_metrics(ctx, time, thrust_total, mask):
    """Helper to calculate metrics and store in context."""
    t_slice = time[mask]
    thrust_slice = thrust_total[mask]

    burn_dur = t_slice[-1] - t_slice[0]
    total_impulse = float(np.trapz(thrust_slice, t_slice))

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

    # Using np.argmax on boolean array finds first True
    # If no True values, argmax returns 0, which we handled in compute_metrics check
    start_idx = np.argmax(mask)
    # Find last True
    end_idx = len(mask) - np.argmax(mask[::-1]) - 1

    extra_frac = app.extra_data_slider.get() / 100
    extra_pts = max(1, int(len(mask) * extra_frac))

    start_idx = max(0, start_idx - extra_pts)
    end_idx = min(len(mask) - 1, end_idx + extra_pts)

    mask[start_idx:end_idx+1] = True
    return mask


def create_plot_window(app, title, x, y, xlab, ylab, legend, color, fit=None):
    """Create a generic plot window with optional fit line."""
    # This might be deprecated now that we have StandardPlotWindow in handlers/base_plot.py
    # But keeping it for backward compatibility if used elsewhere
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
