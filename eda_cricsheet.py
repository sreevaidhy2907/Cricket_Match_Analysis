# eda_cricsheet.py
# 10 presentation-ready visualisations from cricsheet.db
# - displays plots and saves PNG/HTML to eda_plots/
# - uses matplotlib, seaborn, and plotly
# - adds numeric labels to bar charts

import os
import sqlite3
import warnings
from textwrap import shorten

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

# ---------------------- CONFIG ----------------------
DB_FILE = "cricsheet.db"
OUT_DIR = "eda_plots"
SHOW = True  # True => display plots; False => only save
TOP_N = 20   # default for top lists
sns.set_theme(style="whitegrid", context="talk")
warnings.filterwarnings("ignore")
os.makedirs(OUT_DIR, exist_ok=True)
# ----------------------------------------------------

# Utility helpers -----------------------------------------------------------
def fetch_df(sql: str, params=None):
    """Return a pandas DataFrame from SQL query."""
    with sqlite3.connect(DB_FILE) as conn:
        return pd.read_sql_query(sql, conn, params=params or [])

def save_png(fig, name: str):
    path = os.path.join(OUT_DIR, f"{name}.png")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    if SHOW:
        plt.show()
    else:
        plt.close(fig)
    print(f"[SAVED PNG] {path}")

def save_plotly(fig, name: str):
    path = os.path.join(OUT_DIR, f"{name}.html")
    fig.write_html(path, include_plotlyjs="cdn")
    if SHOW:
        fig.show()
    print(f"[SAVED HTML] {path}")

def add_bar_labels_horiz(ax, fmt="{:,.0f}", x_pad=0.02):
    """Add numeric labels for horizontal barplot (Seaborn/Matplotlib)."""
    for p in ax.patches:
        width = p.get_width()
        if np.isfinite(width):
            x = width + (ax.get_xlim()[1] * x_pad)
            y = p.get_y() + p.get_height() / 2
            ax.text(x, y, fmt.format(width), va='center', fontsize=9)

def add_bar_labels_vert(ax, fmt="{:,.0f}", y_pad=0.02):
    """Add numeric labels for vertical barplot."""
    for p in ax.patches:
        height = p.get_height()
        if np.isfinite(height):
            x = p.get_x() + p.get_width() / 2
            y = height + (ax.get_ylim()[1] * y_pad)
            ax.text(x, y, fmt.format(height), ha='center', fontsize=9)
# ---------------------------------------------------------------------------

def plot_top_batsmen_per_format():
    """
    Plot 3 subplots (Test/ODI/T20) showing top N batsmen by total runs for each format.
    Saves: 01_top_batsmen_per_format.png
    """
    sql = """
        SELECT m.match_type, d.batsman, SUM(d.runs_batsman) AS total_runs
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE d.batsman IS NOT NULL AND TRIM(d.batsman) <> ''
        GROUP BY m.match_type, d.batsman
    """
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Top batsmen plot — no data")
        return

    # Keep only the three main match types present in your data (Test/ODI/T20)
    df = df[df["match_type"].notna()]
    types = df["match_type"].unique()
    # For deterministic order:
    ordered_types = [t for t in ["Test", "ODI", "T20"] if t in types] + [t for t in types if t not in ["Test", "ODI", "T20"]]

    ncols = len(ordered_types)
    fig, axes = plt.subplots(nrows=1, ncols=ncols, figsize=(6 * ncols, 8), sharey=False)
    if ncols == 1:
        axes = [axes]

    for ax, mt in zip(axes, ordered_types):
        sub = df[df["match_type"] == mt].sort_values("total_runs", ascending=False).head(TOP_N)
        sns.barplot(data=sub, x="total_runs", y="batsman", ax=ax, palette="viridis")
        ax.set_title(f"Top {TOP_N} Batsmen — {mt}")
        ax.set_xlabel("Total Runs")
        ax.set_ylabel("")
        add_bar_labels_horiz(ax)
    fig.suptitle("Top Batsmen by Total Runs (per Format)", fontsize=16, y=0.94)
    save_png(fig, "01_top_batsmen_per_format")

def plot_top_bowlers_per_format():
    """
    Plot top N bowlers by wickets per format (exclude run-outs).
    Saves: 02_top_bowlers_per_format.png
    """
    # non-bowler wickets to exclude (lowercase)
    exclude = ["run out", "retired hurt", "retired out", "obstructing the field", "timed out", "retired"]
    placeholders = ",".join("?" for _ in exclude)
    sql = f"""
        SELECT m.match_type, d.bowler,
               SUM(CASE WHEN d.wicket_kind IS NOT NULL AND LOWER(d.wicket_kind) NOT IN ({placeholders})
                        THEN 1 ELSE 0 END) AS wickets
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE d.bowler IS NOT NULL AND TRIM(d.bowler) <> ''
        GROUP BY m.match_type, d.bowler
    """
    df = fetch_df(sql, params=exclude)
    if df.empty:
        print("[SKIP] Top bowlers plot — no data")
        return

    types = df["match_type"].unique()
    ordered_types = [t for t in ["Test", "ODI", "T20"] if t in types] + [t for t in types if t not in ["Test", "ODI", "T20"]]

    ncols = len(ordered_types)
    fig, axes = plt.subplots(nrows=1, ncols=ncols, figsize=(6 * ncols, 8), sharey=False)
    if ncols == 1:
        axes = [axes]

    for ax, mt in zip(axes, ordered_types):
        sub = df[df["match_type"] == mt].sort_values("wickets", ascending=False).head(TOP_N)
        sns.barplot(data=sub, x="wickets", y="bowler", ax=ax, palette="magma")
        ax.set_title(f"Top {TOP_N} Bowlers — {mt}")
        ax.set_xlabel("Wickets (bowler-credited)")
        ax.set_ylabel("")
        add_bar_labels_horiz(ax)
    fig.suptitle("Top Bowlers by Wickets (per Format)", fontsize=16, y=0.94)
    save_png(fig, "02_top_bowlers_per_format")

def plot_runs_per_delivery_dist():
    """
    Histogram of runs per delivery (runs_total).
    Saves: 03_runs_per_delivery_hist.png
    """
    sql = "SELECT runs_total FROM deliveries WHERE runs_total IS NOT NULL"
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Runs per delivery — no data")
        return

    fig, ax = plt.subplots(figsize=(10, 5))
    bins = np.arange(-0.5, df["runs_total"].max() + 1.5, 1)
    ax.hist(df["runs_total"], bins=bins, color="#4C72B0", edgecolor="white")
    ax.set_title("Distribution of Runs per Delivery")
    ax.set_xlabel("Runs on delivery")
    ax.set_ylabel("Frequency")
    save_png(fig, "03_runs_per_delivery_hist")

def plot_avg_runs_per_over_by_type():
    """
    Line chart: average runs per over by match_type (ODI/T20/Test)
    Saves: 04_avg_runs_per_over_by_type.png
    """
    sql = """
        SELECT m.match_type, d.over, AVG(d.runs_total) AS avg_runs
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, d.over
        ORDER BY m.match_type, d.over
    """
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Avg runs per over — no data")
        return

    # Clip typical overs for readability
    df = df.copy()
    df = df[~((df["match_type"] == "ODI") & (df["over"] > 49))]
    df = df[~((df["match_type"] == "T20") & (df["over"] > 19))]

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.lineplot(data=df, x="over", y="avg_runs", hue="match_type", marker="o", ax=ax)
    ax.set_title("Average Runs by Over (per Match Type)")
    ax.set_xlabel("Over")
    ax.set_ylabel("Average Runs in Over")
    ax.legend(title="Match Type")
    save_png(fig, "04_avg_runs_per_over_by_type")

def plot_victory_margin_runs_hist_plotly():
    """
    Interactive histogram (Plotly) of victory margin by runs.
    Saves: 05_victory_margin_runs.html
    """
    sql = "SELECT victory_margin_runs FROM matches WHERE victory_margin_runs IS NOT NULL AND victory_margin_runs > 0"
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Victory margin (runs) — no data")
        return

    fig = px.histogram(df, x="victory_margin_runs", nbins=40,
                       title="Victory Margin by Runs (All Formats)",
                       labels={"victory_margin_runs": "Margin (runs)"},
                       color_discrete_sequence=["#55A868"])
    fig.update_layout(bargap=0.05)
    save_plotly(fig, "05_victory_margin_runs")

def plot_victory_margin_wickets_hist_plotly():
    """
    Interactive histogram (Plotly) of victory margin by wickets.
    Saves: 06_victory_margin_wickets.html
    """
    sql = "SELECT victory_margin_wickets FROM matches WHERE victory_margin_wickets IS NOT NULL AND victory_margin_wickets > 0"
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Victory margin (wickets) — no data")
        return

    fig = px.histogram(df, x="victory_margin_wickets", nbins=20,
                       title="Victory Margin by Wickets (All Formats)",
                       labels={"victory_margin_wickets": "Margin (wickets)"},
                       color_discrete_sequence=["#FFA15A"])
    fig.update_layout(bargap=0.05)
    save_plotly(fig, "06_victory_margin_wickets")

def plot_top_venues():
    """
    Horizontal bar: Top 15 venues by match count.
    Saves: 07_top_venues.png
    """
    sql = """
        SELECT venue, COUNT(*) AS count
        FROM matches
        WHERE venue IS NOT NULL AND TRIM(venue) <> ''
        GROUP BY venue
        ORDER BY count DESC
        LIMIT 15
    """
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Top venues — no data")
        return

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=df, x="count", y="venue", palette="coolwarm", ax=ax)
    ax.set_title("Top 15 Venues by Number of Matches")
    ax.set_xlabel("Matches")
    ax.set_ylabel("Venue")
    add_bar_labels_horiz(ax)
    save_png(fig, "07_top_venues")

def plot_top_partnerships():
    """
    Top partnerships by runs: group by match_id, inning_number, batsman+non_striker.
    Saves: 08_top_partnerships.png
    """
    # Partnership approximation: sum of runs_total where batsman & non_striker same pair
    sql = """
        SELECT match_id, inning_number, batsman, non_striker, SUM(runs_total) AS partnership_runs
        FROM deliveries
        WHERE batsman IS NOT NULL AND non_striker IS NOT NULL
        GROUP BY match_id, inning_number, batsman, non_striker
        ORDER BY partnership_runs DESC
        LIMIT 20
    """
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Top partnerships — no data")
        return

    # Shorten pair names for labels
    df["pair"] = df.apply(lambda r: f"{shorten(r['batsman'], width=20)} / {shorten(r['non_striker'], width=20)}", axis=1)
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.barplot(data=df, x="partnership_runs", y="pair", palette="Spectral", ax=ax)
    ax.set_title("Top 20 Partnerships by Runs")
    ax.set_xlabel("Partnership Runs")
    ax.set_ylabel("Batsmen Pair")
    add_bar_labels_horiz(ax)
    save_png(fig, "08_top_partnerships")

def plot_boundaries_by_player():
    """
    Top players by total boundaries (4s + 6s) per format — combined into one figure with subplots.
    Saves: 09_boundaries_per_format.png
    """
    sql = """
        SELECT m.match_type, d.batsman,
               SUM(CASE WHEN d.runs_batsman IN (4,6) THEN 1 ELSE 0 END) AS boundaries
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE d.batsman IS NOT NULL
        GROUP BY m.match_type, d.batsman
    """
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Boundaries by player — no data")
        return

    types = [t for t in ["Test", "ODI", "T20"] if t in df["match_type"].unique()]
    ncols = len(types) if types else 1
    fig, axes = plt.subplots(nrows=1, ncols=ncols, figsize=(6 * ncols, 8))
    if ncols == 1:
        axes = [axes]
    for ax, mt in zip(axes, types):
        sub = df[df["match_type"] == mt].sort_values("boundaries", ascending=False).head(TOP_N)
        sns.barplot(data=sub, x="boundaries", y="batsman", ax=ax, palette="cubehelix")
        ax.set_title(f"Top {TOP_N} Boundary Hitters — {mt}")
        add_bar_labels_horiz(ax)
    fig.suptitle("Top Boundary Hitters (4s + 6s) per Format", fontsize=16, y=0.94)
    save_png(fig, "09_boundaries_per_format")

def plot_matches_per_year():
    """
    Line plot: number of matches per year (all formats).
    Saves: 10_matches_per_year.png
    """
    # Attempt to parse date; matches.date in ETL was first date string
    sql = "SELECT match_id, date FROM matches WHERE date IS NOT NULL"
    df = fetch_df(sql)
    if df.empty:
        print("[SKIP] Matches per year — no data")
        return

    # parse date to year robustly
    df["date_parsed"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = df["date_parsed"].dt.year
    df = df[df["year"].notna()]
    yearly = df.groupby("year").size().reset_index(name="matches")
    if yearly.empty:
        print("[SKIP] Matches per year — no parsable dates")
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    sns.lineplot(data=yearly, x="year", y="matches", marker="o", ax=ax)
    ax.set_title("Matches per Year")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of Matches")
    for x, y in zip(yearly["year"], yearly["matches"]):
        ax.text(x, y + max(yearly["matches"]) * 0.01, int(y), ha="center", fontsize=9)
    save_png(fig, "10_matches_per_year")

# ----------------- Run all plots in sequence -----------------
def main():
    if not os.path.exists(DB_FILE):
        print(f"[FATAL] Database file '{DB_FILE}' not found. Run ETL first.")
        return

    print("Running EDA plots — saving to:", OUT_DIR)
    plot_top_batsmen_per_format()          # 01
    plot_top_bowlers_per_format()          # 02
    plot_runs_per_delivery_dist()          # 03
    plot_avg_runs_per_over_by_type()       # 04
    plot_victory_margin_runs_hist_plotly() # 05
    plot_victory_margin_wickets_hist_plotly() # 06
    plot_top_venues()                      # 07
    plot_top_partnerships()                # 08
    plot_boundaries_by_player()            # 09
    plot_matches_per_year()                # 10

    print("EDA complete. Files in:", OUT_DIR)

if __name__ == "__main__":
    main()