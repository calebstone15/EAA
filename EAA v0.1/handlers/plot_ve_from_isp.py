from utils import apply_extra_data
import tkinter as tk
from tkinter import simpledialog
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols:
        return

    # Prompt inputs
    fuel_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of fuel (mdot_fuel) in lbs/s:", parent=app)
    oxidizer_mdot = simpledialog.askfloat("Input", "Enter the mass flow rate of oxidizer (mdot_oxidizer) in lbs/s:", parent=app)
    if fuel_mdot is None or oxidizer_mdot is None:
        return

    mdot_lbs = fuel_mdot + oxidizer_mdot
    mdot = mdot_lbs / 32.174
    gravity = 32.174

    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    thrust = ctx.df.loc[mask, ctx.thrust_cols].sum(axis=1).iloc[::ds].values

    isp = thrust / (mdot * gravity)
    gravity_m_s2 = 9.80665
    ve = isp * gravity_m_s2

    StandardPlotWindow(
        app,
        title="Exhaust Velocity (Ve) vs Time",
        x_data=time,
        y_data=ve,
        x_label="Time (s)",
        y_label="Exhaust Velocity (m/s)",
        series_label="Ve",
        y_color="blue",
        interaction_mode="avg"
    )
