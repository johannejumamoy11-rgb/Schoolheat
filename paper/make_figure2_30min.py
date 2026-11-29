"""
Regenerate Figure 2: XGBoost 30-minute adaptive forecasts with nominal 95% intervals.

Usage:
    python make_figure2_30min.py --data-dir "C:\\Users\\User\\Downloads\\adaptive_schoolheat_outputs"

If you run this from the folder that contains adaptive_schoolheat_outputs,
you can omit --data-dir:

    python make_figure2_30min.py

Optional:
    python make_figure2_30min.py --all-days
        Also exports the eight-panel version used in the current Word document.
"""

import argparse
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

MODELS = ["SARIMAX", "Random Forest", "LightGBM", "XGBoost", "MLP"]


def load_outputs(data_dir: Path):
    forecast_path = data_dir / "test_forecasts_with_intervals.csv"
    comparison_path = data_dir / "model_comparison_RMSE_MAPE_coverage.csv"

    if not forecast_path.exists():
        raise FileNotFoundError(
            f"Could not find {forecast_path}. "
            "Run the notebook through section 8 first, or pass --data-dir."
        )

    test = pd.read_csv(forecast_path)
    for col in ("date", "origin", "target"):
        test[col] = pd.to_datetime(test[col])

    winner = "XGBoost"
    if comparison_path.exists():
        comparison = pd.read_csv(comparison_path)
        candidates = comparison.query(
            "protocol == 'adaptive' and horizon_min == 30 and model in @MODELS"
        ).sort_values("RMSE_C")
        if not candidates.empty:
            winner = str(candidates.iloc[0]["model"])

    return test, winner


def plot_style(ax):
    ax.grid(axis="y", color="0.88", linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))


def make_single_day(test: pd.DataFrame, winner: str, out_path: Path):
    plot_day = test["date"].drop_duplicates().max()

    g = test.query(
        "protocol == 'adaptive' and horizon_min == 30 "
        "and model == @winner and date == @plot_day"
    ).sort_values("target")

    if g.empty:
        raise ValueError(
            f"No adaptive 30-minute forecasts found for {winner} on {plot_day.date()}."
        )

    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=200)

    ax.fill_between(
        g["target"],
        g["lower95"].to_numpy(),
        g["upper95"].to_numpy(),
        color="0.82",
        alpha=0.9,
        linewidth=0,
        label="95% prediction interval",
    )
    ax.plot(g["target"], g["actual"], color="black", linewidth=1.8,
            label="Observed")
    ax.plot(g["target"], g["forecast"], color="0.38", linestyle="--",
            linewidth=1.8, label="30-minute forecast")

    ax.set_ylabel("Average heat index (°C)")
    ax.set_xlabel(f"Target time ({plot_day.strftime('%B %d, %Y')})")
    ax.set_title(f"{winner}: 30-minute-ahead heat-index forecast")
    plot_style(ax)
    ax.legend(loc="upper left", frameon=False)

    fig.autofmt_xdate(rotation=0)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved single-day figure: {out_path}")
    print(f"Selected model: {winner}; plot day: {plot_day.date()}")


def make_all_days(test: pd.DataFrame, winner: str, out_path: Path):
    days = sorted(test["date"].drop_duplicates())
    nrows = (len(days) + 3) // 4
    fig, axs = plt.subplots(
        nrows, 4, figsize=(14, 3 * nrows), sharex=True, sharey=True,
        squeeze=False,
    )
    axs = axs.ravel()

    for ax, day in zip(axs, days):
        g = test.query(
            "protocol == 'adaptive' and horizon_min == 30 "
            "and model == @winner and date == @day"
        ).sort_values("target")

        ax.fill_between(
            g["target"], g["lower95"], g["upper95"],
            color="0.82", alpha=0.9, linewidth=0,
        )
        ax.plot(g["target"], g["actual"], color="black", linewidth=1.1,
                label="Observed")
        ax.plot(g["target"], g["forecast"], color="0.38", linestyle="--",
                linewidth=1.1, label="Forecast")
        ax.set(title=str(day.date()), xlabel="Target time")
        plot_style(ax)

    for ax in axs[len(days):]:
        ax.set_visible(False)

    axs[0].legend(loc="upper left", fontsize=8, frameon=False)
    fig.suptitle(
        f"{winner}: 30-minute adaptive forecasts and nominal 95% intervals"
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved eight-day figure: {out_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate a clean 30-minute forecast figure from notebook outputs."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path.cwd() / "adaptive_schoolheat_outputs",
        help="Folder containing the notebook CSV outputs.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output PNG path for the single-day figure.",
    )
    parser.add_argument(
        "--all-days",
        action="store_true",
        help="Also export the multi-panel figure across all test days.",
    )
    args = parser.parse_args()

    test, winner = load_outputs(args.data_dir)

    out = args.out or Path(__file__).with_name("Figure2_30min_reference_style.png")
    make_single_day(test, winner, out)

    if args.all_days:
        all_out = out.with_name("Figure2_30min_all_days.png")
        make_all_days(test, winner, all_out)


if __name__ == "__main__":
    main()
