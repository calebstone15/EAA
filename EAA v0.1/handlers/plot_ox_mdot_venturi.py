# handlers/plot_ox_mdot_venturi.py
# Calculates Oxidizer Mass Flow Rate (Mdot) from Venturi measurements
# Equation: ṁ = Cd × Y × A₂ × √( 2ρ(P₁-P₂) / (1 - (A₂/A₁)²) )

import tkinter as tk
from tkinter import messagebox
from .venturi_plot_base import VenturiMdotWindow

def run(app):
    """Open a window to calculate Oxidizer Mdot from Venturi measurements"""
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None:
        messagebox.showerror("Error", "Please load a CSV file first.")
        return
    
    # Create the venturi calculator window
    VenturiMdotWindow(
        app,
        propellant_type="Oxidizer",
        default_rho="1141",
        line_color="orange"
    )
