from utils import apply_extra_data
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or ctx.chamber_col is None:
        return
    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    press = ctx.df[ctx.chamber_col][mask].iloc[::ds].values

    StandardPlotWindow(
        app,
        title="Chamber Pressure vs Time",
        x_data=time,
        y_data=press,
        x_label="Time (s)",
        y_label="Pressure (psi)",
        series_label="Pressure",
        y_color="red",
        interaction_mode="avg"
    )
