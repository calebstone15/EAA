# handlers/venturi_plot_base.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from utils import apply_extra_data

class VenturiMdotWindow(tk.Toplevel):
    """Window for calculating mass flow rate from venturi measurements"""

    # Default density values (kg/m³)
    FLUID_DENSITIES = {
        "Water": 1000.0,
        "RP-1/Kerosene": 820.0,
        "LOX": 1141.0,
        "N2O": 1220.0,
        "Ethanol": 789.0,
        "Custom": None
    }

    # Unit conversion constants
    PSI_TO_PA = 6894.76
    IN2_TO_M2 = 0.00064516  # square inches to square meters

    def __init__(self, app, propellant_type="Oxidizer", default_rho="1141", line_color="orange"):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.propellant_type = propellant_type
        self.line_color = line_color

        self.title(f"{propellant_type} Mdot from Venturi")
        self.geometry("1200x850")

        # Variables for inputs
        self.p1_col_var = tk.StringVar()
        self.p2_col_var = tk.StringVar()
        self.a1_var = tk.StringVar(value="0.5")  # Area 1 in in²
        self.a2_var = tk.StringVar(value="0.25")  # Area 2 (throat) in in²
        self.cd_var = tk.StringVar(value="0.98")  # Discharge coefficient
        self.y_var = tk.StringVar(value="1.0")  # Expansion factor (1 for incompressible)
        self.rho_var = tk.StringVar(value=default_rho)  # Density in kg/m³

        self._build_ui()

    def _build_ui(self):
        """Build the calculator UI"""
        main_frame = tk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Title
        title_label = tk.Label(
            main_frame,
            text=f"{self.propellant_type} Mass Flow Rate from Venturi",
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=10)

        # Equation display
        equation_frame = tk.LabelFrame(main_frame, text="Venturi Equation", font=("Arial", 12, "bold"))
        equation_frame.pack(fill=tk.X, pady=10, padx=10)

        eq_label = tk.Label(
            equation_frame,
            text="ṁ = Cd × Y × A₂ × √( 2ρ(P₁-P₂) / (1 - (A₂/A₁)²) )",
            font=("Arial", 14, "italic")
        )
        eq_label.pack(pady=10)

        # Description
        desc_label = tk.Label(
            equation_frame,
            text="Cd=discharge coefficient, Y=expansion factor (1 for liquids), ρ=fluid density, A=cross-sectional areas",
            font=("Arial", 9),
            fg="gray"
        )
        desc_label.pack(pady=5)

        # Input frame container
        input_container = tk.Frame(main_frame)
        input_container.pack(fill=tk.X, pady=10)

        # Left column: Pressure columns selection
        left_frame = tk.LabelFrame(input_container, text="Pressure Selection", font=("Arial", 11, "bold"))
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # Get available pressure columns from the CSV
        columns = list(self.ctx.df.columns)

        # P1 selection
        p1_frame = tk.Frame(left_frame)
        p1_frame.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(p1_frame, text="P₁ (Upstream) Column:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.p1_combo = ttk.Combobox(p1_frame, textvariable=self.p1_col_var, values=columns, state="readonly", width=30)
        self.p1_combo.pack(side=tk.LEFT, padx=10)

        # P2 selection
        p2_frame = tk.Frame(left_frame)
        p2_frame.pack(fill=tk.X, pady=5, padx=10)
        tk.Label(p2_frame, text="P₂ (Downstream/Throat) Column:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.p2_combo = ttk.Combobox(p2_frame, textvariable=self.p2_col_var, values=columns, state="readonly", width=30)
        self.p2_combo.pack(side=tk.LEFT, padx=10)

        tk.Label(left_frame, text="(Pressures assumed to be in PSI)", font=("Arial", 9), fg="gray").pack(pady=5)

        # Right column: Area and coefficient inputs
        right_frame = tk.LabelFrame(input_container, text="Venturi Parameters", font=("Arial", 11, "bold"))
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        params_grid = tk.Frame(right_frame)
        params_grid.pack(fill=tk.X, pady=10, padx=10)

        # A1 input
        tk.Label(params_grid, text="A₁ (Upstream Area, in²):", font=("Arial", 10)).grid(row=0, column=0, sticky="e", pady=5)
        tk.Entry(params_grid, textvariable=self.a1_var, width=12).grid(row=0, column=1, padx=10, pady=5)

        # A2 input
        tk.Label(params_grid, text="A₂ (Throat Area, in²):", font=("Arial", 10)).grid(row=1, column=0, sticky="e", pady=5)
        tk.Entry(params_grid, textvariable=self.a2_var, width=12).grid(row=1, column=1, padx=10, pady=5)

        # Cd input
        tk.Label(params_grid, text="Cd (Discharge Coefficient):", font=("Arial", 10)).grid(row=2, column=0, sticky="e", pady=5)
        tk.Entry(params_grid, textvariable=self.cd_var, width=12).grid(row=2, column=1, padx=10, pady=5)
        tk.Label(params_grid, text="(typically 0.95-0.99)", font=("Arial", 9), fg="gray").grid(row=2, column=2, sticky="w")

        # Y input (expansion factor)
        tk.Label(params_grid, text="Y (Expansion Factor):", font=("Arial", 10)).grid(row=3, column=0, sticky="e", pady=5)
        tk.Entry(params_grid, textvariable=self.y_var, width=12).grid(row=3, column=1, padx=10, pady=5)
        tk.Label(params_grid, text="(1.0 for incompressible)", font=("Arial", 9), fg="gray").grid(row=3, column=2, sticky="w")

        # Density selection frame
        density_frame = tk.LabelFrame(main_frame, text="Fluid Density", font=("Arial", 11, "bold"))
        density_frame.pack(fill=tk.X, pady=10, padx=10)

        density_inner = tk.Frame(density_frame)
        density_inner.pack(fill=tk.X, pady=10, padx=10)

        tk.Label(density_inner, text="ρ (kg/m³):", font=("Arial", 10)).pack(side=tk.LEFT)
        tk.Entry(density_inner, textvariable=self.rho_var, width=12).pack(side=tk.LEFT, padx=10)

        # Quick select buttons for common fluids
        tk.Label(density_inner, text="Quick Select:", font=("Arial", 10)).pack(side=tk.LEFT, padx=20)
        for fluid, density in self.FLUID_DENSITIES.items():
            if density is not None:
                btn = tk.Button(
                    density_inner,
                    text=fluid,
                    command=lambda d=density: self.rho_var.set(str(d)),
                    font=("Arial", 9)
                )
                btn.pack(side=tk.LEFT, padx=3)

        # Calculate button
        calc_btn = tk.Button(
            main_frame,
            text="Calculate & Plot Mdot",
            command=self._calculate_and_plot,
            font=("Arial", 14, "bold"),
            bg="#4CAF50",
            fg="white"
        )
        calc_btn.pack(pady=15)

        # Plot frame
        self.plot_frame = tk.Frame(main_frame)
        self.plot_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Result label
        self.result_label = tk.Label(
            main_frame,
            text="Select pressure columns and enter parameters, then click Calculate",
            font=("Arial", 12),
            fg="gray"
        )
        self.result_label.pack(pady=10)

    def _validate_inputs(self):
        """Validate user inputs"""
        p1_col = self.p1_col_var.get()
        p2_col = self.p2_col_var.get()

        if not p1_col or not p2_col:
            messagebox.showerror("Error", "Please select both P1 and P2 pressure columns.")
            return None

        try:
            a1_in2 = float(self.a1_var.get())
            a2_in2 = float(self.a2_var.get())
            cd = float(self.cd_var.get())
            y = float(self.y_var.get())
            rho = float(self.rho_var.get())

            if a1_in2 <= 0 or a2_in2 <= 0:
                messagebox.showerror("Error", "Areas must be positive values.")
                return None
            if a2_in2 >= a1_in2:
                messagebox.showerror("Error", "A₂ (throat) must be smaller than A₁ (upstream).")
                return None
            if cd <= 0 or cd > 1:
                messagebox.showerror("Error", "Discharge coefficient must be between 0 and 1.")
                return None

            return (p1_col, p2_col, a1_in2, a2_in2, cd, y, rho)
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numeric parameters.")
            return None

    def _get_venturi_mdot(self, params):
        """Calculate mdot from venturi params and dataframe"""
        p1_col, p2_col, a1_in2, a2_in2, cd, y, rho = params

        # Convert areas to m²
        a1 = a1_in2 * self.IN2_TO_M2
        a2 = a2_in2 * self.IN2_TO_M2

        mask = apply_extra_data(self.app)
        ds = max(self.app.downsampling_slider.get(), 1)

        time = self.ctx.df[self.ctx.time_col][mask].iloc[::ds].values
        p1_psi = self.ctx.df[p1_col][mask].iloc[::ds].values.astype(float)
        p2_psi = self.ctx.df[p2_col][mask].iloc[::ds].values.astype(float)

        p1_pa = p1_psi * self.PSI_TO_PA
        p2_pa = p2_psi * self.PSI_TO_PA

        delta_p = np.maximum(p1_pa - p2_pa, 0)

        beta_sq = (a2 / a1) ** 2
        denominator = 1 - beta_sq
        mdot = cd * y * a2 * np.sqrt(2 * rho * delta_p / denominator)

        return time, np.nan_to_num(mdot, nan=0.0)

    def _update_plot(self, time, mdot):
        """Update the plot with new data"""
        for widget in self.plot_frame.winfo_children():
            widget.destroy()

        fig, ax = plt.subplots(figsize=(10, 4), dpi=100)
        canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        ax.plot(time, mdot, label="Raw Data", color=self.line_color, alpha=0.4, linewidth=1)
        smoothed_line, = ax.plot(time, mdot, label="Smoothed Data", color=self.line_color, linewidth=2)

        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Mass Flow Rate (kg/s)")
        ax.set_title(f"{self.propellant_type} Mass Flow Rate from Venturi")
        ax.legend()
        ax.grid(True)
        fig.tight_layout()

        self._setup_plot_interactions(fig, ax, canvas, time, mdot, smoothed_line)
        canvas.draw()

    def _setup_plot_interactions(self, fig, ax, canvas, time, mdot, smoothed_line):
        """Setup click events and controls for the plot"""
        points = []
        avg_line = None

        def on_click(event):
            nonlocal points, avg_line
            if event.inaxes != ax:
                return

            if len(points) == 2:
                points.clear()
                while len(ax.lines) > 2:
                    ax.lines[-1].remove()
                if avg_line:
                    avg_line.remove()
                    avg_line = None
                canvas.draw()

            points.append((event.xdata, event.ydata))
            ax.plot(event.xdata, event.ydata, 'ro', markersize=8)
            canvas.draw()

            if len(points) == 2:
                x1, _ = points[0]
                x2, _ = points[1]
                idx1 = np.searchsorted(time, min(x1, x2))
                idx2 = np.searchsorted(time, max(x1, x2))
                avg_mdot = np.mean(mdot[idx1:idx2+1])

                avg_line, = ax.plot([min(x1, x2), max(x1, x2)], [avg_mdot, avg_mdot],
                                   'r--', linewidth=2, label=f"Avg: {avg_mdot:.4f} kg/s")
                ax.legend()
                canvas.draw()
                avg_label.config(text=f"Average ṁ in selected range: {avg_mdot:.4f} kg/s")

        canvas.mpl_connect("button_press_event", on_click)

        controls_frame = tk.Frame(self.plot_frame)
        controls_frame.pack(fill=tk.X, pady=5)

        def update_smoothing(val):
            window = smoothing_slider.get()
            if window > 1:
                smoothed = np.convolve(mdot, np.ones(window) / window, mode='same')
                smoothed_line.set_ydata(smoothed)
            else:
                smoothed_line.set_ydata(mdot)
            canvas.draw()

        smoothing_slider = tk.Scale(
            controls_frame, from_=1, to=100, orient=tk.HORIZONTAL,
            label="Smoothing", command=update_smoothing
        )
        smoothing_slider.set(1)
        smoothing_slider.pack(side=tk.LEFT, padx=10)

        def save_plot():
            path = filedialog.asksaveasfilename(defaultextension=".png")
            if path:
                fig.savefig(path)
                messagebox.showinfo("Saved", f"Plot saved to {path}")

        tk.Button(controls_frame, text="Save Plot", command=save_plot).pack(side=tk.LEFT, padx=10)

        avg_label = tk.Label(controls_frame, text="Click two points to calculate avg", font=("Arial", 11))
        avg_label.pack(side=tk.LEFT, padx=20)

        avg_overall = np.nanmean(mdot[mdot > 0])
        max_val = np.nanmax(mdot)
        self.result_label.config(text=f"Overall Avg: {avg_overall:.4f} kg/s | Max: {max_val:.4f} kg/s", fg="green")

    def _calculate_and_plot(self):
        """Calculate mass flow rate and plot over time"""
        params = self._validate_inputs()
        if not params:
            return

        try:
            time, mdot = self._get_venturi_mdot(params)
            self._update_plot(time, mdot)
        except Exception as e:
            messagebox.showerror("Error", f"Calculation failed: {e}")
