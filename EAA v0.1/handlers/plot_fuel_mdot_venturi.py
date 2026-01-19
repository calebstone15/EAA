# handlers/plot_fuel_mdot_venturi.py
# Calculates Fuel Mass Flow Rate (Mdot) from Venturi measurements
# Equation: ṁ = Cd * Y * A2 * sqrt(2ρ₁(P1-P2) / (1 - (A2/A1)²))

import tkinter as tk
from tkinter import messagebox
from .venturi_plot_base import VenturiMdotWindow

def run(app):
    """Open a window to calculate Fuel Mdot from Venturi measurements"""
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None:
        messagebox.showerror("Error", "Please load a CSV file first.")
        return
    
    # Create the venturi calculator window
    VenturiMdotWindow(
        app,
        propellant_type="Fuel",
        default_rho="1000",
        line_color="blue"
    )
