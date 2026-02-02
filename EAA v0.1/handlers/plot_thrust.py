from utils import apply_extra_data
from .base_plot import StandardPlotWindow

def run(app):
    ctx = app.ctx
    if ctx.df is None or ctx.time_col is None or not ctx.thrust_cols:
        return
    mask = apply_extra_data(app)
    ds = max(app.downsampling_slider.get(), 1)
    time = ctx.df[ctx.time_col][mask].iloc[::ds].values
    thrust = ctx.df.loc[mask, ctx.thrust_cols].sum(axis=1).iloc[::ds].values

    StandardPlotWindow(
        app,
        title="Thrust vs Time",
        x_data=time,
        y_data=thrust,
        x_label="Time (s)",
        y_label="Thrust (lbf)",
        series_label="Thrust",
        y_color="blue",
        interaction_mode="avg"
    )
