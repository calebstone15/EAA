from utils import apply_extra_data
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.oxidizer_col is None:
        return
    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    weight = ctx.df[ctx.oxidizer_col][mask].iloc[::ds].values

    StandardPlotWindow(
        app,
        title="Oxidizer Tank Weight",
        x_data=time,
        y_data=weight,
        x_label="Time (s)",
        y_label="Weight (lbf)",
        series_label="Weight",
        y_color="orange",
        interaction_mode="slope"
    )
