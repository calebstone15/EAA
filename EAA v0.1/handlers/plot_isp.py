from utils import apply_extra_data
import tkinter as tk
from tkinter import simpledialog
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols:
        return

    # Prompt the user to input mdot values for fuel and oxidizer in lbs/s
    fuel_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of fuel (mdot_fuel) in lbs/s:", parent=app)
    oxidizer_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of oxidizer (mdot_oxidizer) in lbs/s:", parent=app)
    if fuel_mdot is None or oxidizer_mdot is None:
        return  # Exit if the user cancels the input

    # Calculate total mdot in lbs/s
    mdot_lbs = fuel_mdot + oxidizer_mdot

    # Convert mdot from lbs/s to slugs/s (1 slug = 32.174 lbs)
    mdot = mdot_lbs / 32.174

    # Define gravity constant in ft/s^2
    gravity = 32.174  # ft/s^2

    # Apply extra data mask and downsample
    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    thrust = ctx.df.loc[mask, ctx.thrust_cols].sum(axis=1).iloc[::ds].values  # Calculate thrust from data

    # Calculate ISP
    isp = thrust / (mdot * gravity)

    StandardPlotWindow(
        app,
        title="ISP vs Time",
        x_data=time,
        y_data=isp,
        x_label="Time (s)",
        y_label="ISP (s)",
        series_label="ISP",
        y_color="green",
        interaction_mode="avg"
    )
