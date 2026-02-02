from utils import apply_extra_data
import tkinter as tk
from tkinter import simpledialog
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols or ctx.chamber_col is None:
        return

    # Prompt inputs
    fuel_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of fuel (mdot_fuel) in lbs/s:", parent=app)
    oxidizer_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of oxidizer (mdot_oxidizer) in lbs/s:", parent=app)
    if fuel_mdot is None or oxidizer_mdot is None:
        return

    mdot_lbs = fuel_mdot + oxidizer_mdot
    mdot = mdot_lbs / 32.174

    throat_area = simpledialog.askfloat("Input", "Enter the throat area (in ft^2):", parent=app)
    if throat_area is None:
        return

    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    chamber_pressure = ctx.df[ctx.chamber_col][mask].iloc[::ds].values

    chamber_pressure_lbf_ft2 = chamber_pressure * 144
    c_star_ft_s = (chamber_pressure_lbf_ft2 * throat_area) / mdot
    c_star = c_star_ft_s * 0.3048

    StandardPlotWindow(
        app,
        title="Characteristic Velocity (c*) vs Time",
        x_data=time,
        y_data=c_star,
        x_label="Time (s)",
        y_label="Characteristic Velocity (c*) (m/s)",
        series_label="c*",
        y_color="purple",
        interaction_mode="avg"
    )
