"""Plotly figures. Colours are a colour-blind-checked set that works on light and dark."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
MAGENTA, GREEN, VIOLET, GREY = "#ee7fac", "#008a17", "#6a4ce2", "#8c8c8c"
TIER_COLORS = {"High": BLUE, "Medium": AQUA, "Low": ORANGE}
QUADRANT_STYLE = {"Stars": (BLUE, "star"), "Volume Drivers": (AQUA, "circle"),
                  "High-Ticket Niche": (YELLOW, "diamond"), "Dead Stock Risk": (ORANGE, "x")}
SERIES = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET]

CONFIG = {"displaylogo": False, "scrollZoom": False,
          "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "salespulse_chart"}}


def _style(fig: go.Figure, title: str, height: int = 420) -> go.Figure:
    fig.update_layout(title=dict(text=title, x=0, font_size=16), height=height,
                      margin=dict(l=10, r=10, t=70, b=10), bargap=0.25,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right", title_text=""))
    return fig


def _short(name: str, limit: int = 30) -> str:
    return name if len(name) <= limit else name[: limit - 1] + "…"


def ranking_bar(sku: pd.DataFrame, metric: str, bottom: bool, label: str) -> go.Figure:
    part = sku.sort_values(metric, ascending=bottom).head(10).iloc[::-1]
    fig = go.Figure(go.Bar(
        y=part["product_name"], x=part[metric], orientation="h",
        marker_color=[TIER_COLORS[t] for t in part["tier"]], customdata=part[["tier", "category"]],
        hovertemplate="<b>%{y}</b><br>%{x:,.0f}<br>%{customdata[0]} tier · %{customdata[1]}<extra></extra>"))
    fig.update_yaxes(tickmode="array", tickvals=part["product_name"],
                     ticktext=[_short(n) for n in part["product_name"]], automargin=True)
    fig.update_xaxes(title_text=label)
    return _style(fig, f"{'Bottom' if bottom else 'Top'} 10 by {label.lower()}", 400)


def pareto(sku: pd.DataFrame, label: str) -> go.Figure:
    """Bars = each product's share, line = cumulative share; both on one % axis."""
    ranks = list(range(1, len(sku) + 1))
    fig = go.Figure()
    for tier, color in TIER_COLORS.items():
        mask = (sku["tier"] == tier).to_numpy()
        fig.add_bar(x=[r for r, m in zip(ranks, mask) if m], y=sku.loc[mask, "metric_share"], name=tier,
                    marker_color=color, customdata=sku.loc[mask, "product_name"],
                    hovertemplate="<b>%{customdata}</b><br>Share: %{y:.2f}%<extra></extra>")
    fig.add_scatter(x=ranks, y=sku["cumulative_share"], name="Cumulative %", mode="lines",
                    line=dict(color=GREY, width=2), customdata=sku["product_name"],
                    hovertemplate="%{customdata}<br>Cumulative: %{y:.1f}%<extra></extra>")
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title_text="Product rank")
    fig.update_yaxes(title_text=f"% of {label.lower()}", range=[0, 103])
    return _style(fig, "Pareto curve")


def category_donut(data: pd.DataFrame, metric: str, label: str) -> go.Figure:
    totals = data.groupby("category")[metric].sum().clip(lower=0).sort_values(ascending=False)
    if len(totals) > 7:
        totals = pd.concat([totals.head(6), pd.Series({"Other": totals.iloc[6:].sum()})])
    fig = go.Figure(go.Pie(labels=totals.index, values=totals.values, hole=0.58, sort=False,
                           marker=dict(colors=SERIES[: len(totals)], line=dict(width=2, color="rgba(127,127,127,0.25)")),
                           textinfo="percent", textposition="inside",
                           hovertemplate="%{label}<br>%{value:,.0f} (%{percent})<extra></extra>"))
    _style(fig, f"{label} by category", 440)
    fig.update_layout(legend=dict(orientation="h", y=-0.02, yanchor="top", x=0.5, xanchor="center"))
    return fig


def matrix(sku: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    ranked = sku.nlargest(3, "revenue")["product_name"].tolist()
    positions = dict(zip(ranked, ["top center", "middle left", "bottom right"]))
    for quadrant, (color, symbol) in QUADRANT_STYLE.items():
        part = sku[sku["quadrant"] == quadrant]
        fig.add_scatter(
            x=part["quantity"], y=part["revenue"], name=quadrant, mode="markers+text",
            text=[_short(n, 22) if n in positions else "" for n in part["product_name"]],
            textposition=[positions.get(n, "top center") for n in part["product_name"]],
            marker=dict(color=color, symbol=symbol, size=11), customdata=part[["product_name", "avg_price"]],
            hovertemplate="<b>%{customdata[0]}</b><br>Units: %{x:,.0f}<br>Revenue: %{y:,.0f}"
                          "<br>Avg price: %{customdata[1]:,.0f}<extra></extra>")
    fig.add_vline(x=sku["quantity"].median(), line=dict(color=GREY, dash="dot", width=1))
    fig.add_hline(y=sku["revenue"].median(), line=dict(color=GREY, dash="dot", width=1))
    positive = (sku["quantity"] > 0).all() and (sku["revenue"] > 0).all()
    if positive:
        fig.update_xaxes(type="log")
        fig.update_yaxes(type="log")
    note = " (log scale)" if positive else ""
    fig.update_xaxes(title_text="Units sold" + note)
    fig.update_yaxes(title_text="Revenue" + note)
    return _style(fig, "Volume vs revenue matrix (dotted lines = medians)", 540)


def clusters(sku: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    symbols = ["circle", "diamond", "square", "triangle-up", "cross", "star"]
    for i, segment in enumerate(sorted(sku["segment"].unique())):
        part = sku[sku["segment"] == segment]
        fig.add_scatter(x=part["quantity"], y=part["revenue"], name=segment, mode="markers",
                        marker=dict(color=SERIES[i % len(SERIES)], symbol=symbols[i % len(symbols)], size=11),
                        customdata=part[["product_name", "avg_price"]],
                        hovertemplate="<b>%{customdata[0]}</b><br>Units: %{x:,.0f}<br>Revenue: %{y:,.0f}"
                                      "<br>Avg price: %{customdata[1]:,.0f}<extra></extra>")
    fig.update_xaxes(title_text="Units sold")
    fig.update_yaxes(title_text="Revenue")
    return _style(fig, "K-Means segments (Segment 1 has the highest average revenue)", 500)


def trend(result: dict, label: str, flagged: pd.DataFrame | None = None) -> go.Figure:
    history, table = result["history"], result["table"]
    fig = go.Figure()
    fig.add_scatter(x=table["date"], y=table["upper"], mode="lines", line_width=0, showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=table["date"], y=table["lower"], mode="lines", line_width=0, fill="tonexty",
                    fillcolor="rgba(244,114,48,0.20)", name="~95% band", hoverinfo="skip")
    fig.add_scatter(x=history.index, y=history.values, name="Actual", mode="lines", line=dict(color=BLUE, width=2))
    fig.add_scatter(x=table["date"], y=table["forecast"], name="Forecast", mode="lines",
                    line=dict(color=ORANGE, width=2, dash="dash"))
    if flagged is not None and len(flagged):
        fig.add_scatter(x=flagged["date"], y=flagged["revenue"], name="Anomaly", mode="markers",
                        marker=dict(color=MAGENTA, size=11, symbol="circle-open", line_width=2))
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(title_text=label, rangemode="tozero")
    return _style(fig, f"{label}: history and forecast", 440)


def before_after(totals: dict, keys: list[tuple[str, str]], title: str, unit: str) -> go.Figure:
    fig = go.Figure()
    for case, name, color in (("baseline", "Full price", BLUE), ("scenario", "Discount plan", ORANGE)):
        values = [totals[f"{case}_{key}"] for key, _ in keys]
        fig.add_bar(x=[label for _, label in keys], y=values, name=name, marker_color=color,
                    text=[f"{v:,.0f}" for v in values], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>%{y:,.0f}<extra>" + name + "</extra>")
    fig.update_layout(barmode="group", bargroupgap=0.05)
    fig.update_yaxes(title_text=unit)
    return _style(fig, title, 400)
