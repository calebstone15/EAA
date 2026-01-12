# utils.py
"""
Utility functions for the EAA v0.1 application.
Includes column inference, metric computation, and UI helpers.
"""
import tkinter as tk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

def _find_column_by_keywords(columns, keywords, must_contain=None):
    """
    Find a column name that matches any of the keywords.
    Optionally require another substring (must_contain).
    """
    for col in columns:
        col_lower = col.lower()
        if must_contain and must_contain not in col_lower:
            continue
        for key in keywords:
            if key in col_lower:
                return col
    return None

def infer_columns(app):
    """Infer basic columns in the loaded CSV, prompt if missing."""
    ctx = app.ctx
    df = ctx.df
    columns = list(df.columns)

    # Reset context
    ctx.time_col = None
    ctx.thrust_cols = []
    ctx.chamber_col = None
    ctx.fuel_col = None
    ctx.oxidizer_col = None

    # Infer time
    ctx.time_col = _find_column_by_keywords(columns, ["time", "t"])
    if not ctx.time_col:
        pass

    # Infer thrust
    ctx.thrust_cols = [c for c in columns if "thrust" in c.lower()]

    # Infer chamber pressure
    ctx.chamber_col = _find_column_by_keywords(columns, ["chamber"], must_contain="press")

    # Infer weights
    ctx.fuel_col = _find_column_by_keywords(columns, ["fuel"], must_contain="weight")
    ctx.oxidizer_col = _find_column_by_keywords(columns, ["ox", "oxidizer"], must_contain="weight")

    if ctx.time_col is None or not ctx.thrust_cols:
        manual_column_selection(app, columns)

def _create_labeled_menu(parent, label_text, variable, options, font):
    """Helper to create a label and option menu pair."""
    tk.Label(parent, text=label_text, font=font).pack(anchor="w", pady=(10, 2))
    menu = tk.OptionMenu(parent, variable, *options)
    menu.config(font=font)
    menu.pack(fill=tk.X, pady=(0, 10))

def manual_column_selection(app, columns):
    """Prompt the user to manually select columns with a scrollable interface."""
    ctx = app.ctx
    small_font = ("Arial", 12)

    def set_columns():
        """Set the selected columns in the context."""
        ctx.time_col = time_var.get()
        ctx.thrust_cols = [col for col, var in thrust_vars.items() if var.get()]
        ctx.chamber_col = chamber_var.get()
        ctx.fuel_col = fuel_var.get()
        ctx.oxidizer_col = oxidizer_var.get()
        win.destroy()

    win = tk.Toplevel(app)
    win.title("Select Columns")
    win.geometry("600x700")

    # Main layout
    main_frame = tk.Frame(win)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    canvas = tk.Canvas(main_frame)
    scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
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

    # Time Column
    time_var = tk.StringVar(value=ctx.time_col or columns[0])
    _create_labeled_menu(scrollable_frame, "Time column:", time_var, columns, small_font)

    # Thrust Columns
    tk.Label(
        scrollable_frame,
        text="Thrust columns (select all that apply):",
        font=small_font
    ).pack(anchor="w", pady=(10, 2))

    thrust_frame = tk.Frame(scrollable_frame)
    thrust_frame.pack(fill=tk.X, pady=5)

    thrust_vars = {c: tk.BooleanVar(value=c in ctx.thrust_cols) for c in columns}
    for c, var in thrust_vars.items():
        tk.Checkbutton(thrust_frame, text=c, variable=var, font=("Arial", 10)).pack(anchor="w")

    # Other Columns
    chamber_var = tk.StringVar(value=ctx.chamber_col or columns[0])
    _create_labeled_menu(scrollable_frame, "Chamber pressure column:",
                         chamber_var, columns, small_font)

    fuel_var = tk.StringVar(value=ctx.fuel_col or "")
    _create_labeled_menu(scrollable_frame, "Fuel weight column:",
                         fuel_var, [""] + columns, small_font)

    oxidizer_var = tk.StringVar(value=ctx.oxidizer_col or "")
    _create_labeled_menu(scrollable_frame, "Oxidizer weight column:",
                         oxidizer_var, [""] + columns, small_font)

    # Cleanup and Buttons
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
    """Determine the valid data mask based on custom splice or thrust threshold."""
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

    # Extract valid slices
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
    true_indices = np.where(mask)[0]
    if len(true_indices) == 0:
        return mask

    start_idx = true_indices[0]
    end_idx = true_indices[-1]

    extra_frac = app.extra_data_slider.get() / 100
    extra_pts = max(1, int(len(true_indices) * extra_frac))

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
