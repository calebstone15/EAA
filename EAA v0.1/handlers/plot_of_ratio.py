from utils import apply_extra_data
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None:
        return

    # Check for fuel and oxidizer columns
    if not ctx.fuel_col or not ctx.oxidizer_col:
        return

    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    fuel = ctx.df[ctx.fuel_col][mask].iloc[::ds].values
    ox = ctx.df[ctx.oxidizer_col][mask].iloc[::ds].values

    of_ratio = ox / (fuel + 1e-6)

    StandardPlotWindow(
        app,
        title="O/F Ratio vs Time",
        x_data=time,
        y_data=of_ratio,
        x_label="Time (s)",
        y_label="O/F Ratio",
        series_label="O/F Ratio",
        y_color="purple",
        interaction_mode="avg"
    )
