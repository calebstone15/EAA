"""
Base plot window class for handling standard plotting operations.
Encapsulates common logic for matplotlib integration with Tkinter,
interactive point selection, smoothing, and saving plots.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk


class StandardPlotWindow(tk.Toplevel):
    """
    A reusable plot window that displays a time series (raw and smoothed),
    and supports interactive clicking to calculate averages or slopes.
    """

    def __init__(self, parent, title, x_data, y_data, x_label, y_label,
                 series_label="Data", y_color="blue", interaction_mode="avg"):
        """
        Initialize the plot window.

        Args:
            parent: The parent Tk widget.
            title (str): Window and plot title.
            x_data (array-like): Data for X axis (typically time).
            y_data (array-like): Data for Y axis.
            x_label (str): Label for X axis.
            y_label (str): Label for Y axis.
            series_label (str): Legend label for the data series.
            y_color (str): Color for the data line.
            interaction_mode (str): 'avg' for calculating average over range,
                                    'slope' for calculating slope between points.
        """
        super().__init__(parent)
        self.title(title)
        self.geometry("1280x960")

        self.x_data = np.array(x_data)
        self.y_data = np.array(y_data)
        self.interaction_mode = interaction_mode
        self.y_color = y_color

        # State for interactive selection
        self.points = []
        self.markers = []
        self.selection_line = None

        # Create Figure
        self.fig, self.ax = plt.subplots(figsize=(8, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Plot initial data
        self.ax.plot(self.x_data, self.y_data, label=f"Raw {series_label}",
                     color=y_color, alpha=0.4, linewidth=1)
        self.smoothed_line, = self.ax.plot(self.x_data, self.y_data,
                                           label=f"Smoothed {series_label}",
                                           color=y_color, linewidth=2)

        self.ax.set_xlabel(x_label)
        self.ax.set_ylabel(y_label)
        self.ax.set_title(title)
        self.ax.legend()
        self.ax.grid(True)
        self.fig.tight_layout()

        # Toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, self)
        self.toolbar.update()

        # Connect events
        self.canvas.mpl_connect("button_press_event", self._on_click)

        # Build UI controls
        self._build_ui()

    def _build_ui(self):
        """Build the bottom control panel."""
        self.bottom_frame = tk.Frame(self)
        self.bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

        # Smoothing Slider
        self.smoothing_slider = tk.Scale(
            self.bottom_frame, from_=1, to=100, orient=tk.HORIZONTAL,
            label="Smoothing", command=self._update_smoothing
        )
        self.smoothing_slider.set(1)
        self.smoothing_slider.pack(side=tk.LEFT, padx=10)

        # Result Label
        msg = "Select two points to calculate " + \
              ("average" if self.interaction_mode == "avg" else "slope")
        self.result_label = tk.Label(self.bottom_frame, text=msg, font=("Arial", 12))
        self.result_label.pack(side=tk.LEFT, padx=20)

        # Save Button
        save_btn = tk.Button(self.bottom_frame, text="Save Plot", command=self._save_plot)
        save_btn.pack(side=tk.RIGHT, padx=10)

    def _update_smoothing(self, val):
        """Update the smoothed line based on slider value."""
        window = int(float(val))
        if window > 1:
            smoothed = np.convolve(self.y_data, np.ones(window) / window, mode='same')
            self.smoothed_line.set_ydata(smoothed)
        else:
            self.smoothed_line.set_ydata(self.y_data)
        self.canvas.draw()

    def _save_plot(self):
        """Save the current figure to a file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
            title="Save Plot As",
            parent=self
        )
        if file_path:
            try:
                self.fig.savefig(file_path)
                messagebox.showinfo("Saved", f"Plot saved to {file_path}", parent=self)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save plot: {e}", parent=self)

    def _on_click(self, event):
        """Handle mouse clicks on the plot."""
        if event.inaxes != self.ax:
            return

        # If we already have 2 points, clear everything to start fresh
        if len(self.points) >= 2:
            self.points = []
            for m in self.markers:
                m.remove()
            self.markers = []
            if self.selection_line:
                self.selection_line.remove()
                self.selection_line = None
            self.result_label.config(text="Select two points...")
            self.canvas.draw()

        # Add the new point
        self.points.append((event.xdata, event.ydata))
        marker, = self.ax.plot(event.xdata, event.ydata, 'ro')
        self.markers.append(marker)
        self.canvas.draw()

        # If we now have 2 points, process the selection
        if len(self.points) == 2:
            self._process_selection()

    def _process_selection(self):
        """Calculate and display metrics based on the selected points."""
        x1, y1 = self.points[0]
        x2, y2 = self.points[1]

        # Ensure x1 < x2 for range calculations
        x_min, x_max = min(x1, x2), max(x1, x2)

        if self.interaction_mode == "avg":
            # Calculate average of data points between x_min and x_max
            # Using searchsorted to find indices in the sorted time array
            idx1 = np.searchsorted(self.x_data, x_min)
            idx2 = np.searchsorted(self.x_data, x_max)

            # Extract slice
            y_slice = self.y_data[idx1:idx2 + 1]

            if len(y_slice) > 0:
                avg_val = np.mean(y_slice)
            else:
                avg_val = 0.0

            text = f"Avg: {avg_val:.3f}"
            self.result_label.config(text=text)

            # Draw a visual line. For average, usually we draw a horizontal line
            # at the average level across the selected time span.
            self.selection_line, = self.ax.plot([x_min, x_max], [avg_val, avg_val],
                                                'r--', label=text, linewidth=2)

        elif self.interaction_mode == "slope":
            # Calculate slope between the two click points
            dx = x2 - x1
            dy = y2 - y1
            if abs(dx) < 1e-9:
                slope = 0.0
            else:
                slope = dy / dx

            # Usually we are interested in absolute mdot
            text = f"Slope: {abs(slope):.3f}"
            self.result_label.config(text=text)

            # Draw line connecting the two points
            self.selection_line, = self.ax.plot([x1, x2], [y1, y2],
                                                'r--', label=text, linewidth=2)

        self.ax.legend()
        self.canvas.draw()
