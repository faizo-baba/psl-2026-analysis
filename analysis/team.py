"""Team performance analytics for PSL 2026."""
from __future__ import annotations

import logging
from typing import Dict, Iterable, List

import numpy as np
import pandas as pd

from config import TEAM_NAMES

LOGGER = logging.getLogger(__name__)
POINTS_PER_WIN = 2


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate required columns."""
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def compute_points_table(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Compute PSL points table with wins, losses, points, NRR and form.

    Args:
        matches_df: Match results table.

    Returns:
        Team standings sorted by points and NRR.
    """
    _require_columns(matches_df, {"team1", "team2", "winner", "stage", "team1_score", "team2_score", "team1_overs", "team2_overs"})
    group_matches = matches_df[matches_df["stage"] == "group"].copy()
    nrr = net_run_rate(group_matches)
    form = form_guide(group_matches)
    rows = []
    teams = sorted(set(group_matches["team1"]).union(group_matches["team2"]))
    for team in teams:
        played = group_matches[(group_matches["team1"] == team) | (group_matches["team2"] == team)]
        wins = int((played["winner"] == team).sum())
        losses = int(len(played) - wins)
        rows.append({"Team": team, "P": len(played), "W": wins, "L": losses, "NR": 0, "Pts": wins * POINTS_PER_WIN, "NRR": nrr.get(team, 0.0), "Form": form.get(team, "")})
    return pd.DataFrame(rows).sort_values(["Pts", "NRR"], ascending=[False, False]).reset_index(drop=True)


def _overs_to_balls(overs_value: float) -> int:
    """Convert cricket overs notation to balls."""
    whole = int(float(overs_value))
    balls = int(round((float(overs_value) - whole) * 10))
    return whole * 6 + balls


def net_run_rate(matches_df: pd.DataFrame) -> Dict[str, float]:
    """Calculate net run rate per team.

    Args:
        matches_df: Match results table.

    Returns:
        Mapping of team abbreviation to NRR.
    """
    _require_columns(matches_df, {"team1", "team2", "team1_score", "team2_score", "team1_overs", "team2_overs"})
    stats: dict[str, dict[str, float]] = {team: {"runs_for": 0, "balls_for": 0, "runs_against": 0, "balls_against": 0} for team in TEAM_NAMES}
    for row in matches_df.itertuples(index=False):
        team1_balls = _overs_to_balls(row.team1_overs)
        team2_balls = _overs_to_balls(row.team2_overs)
        stats[row.team1]["runs_for"] += row.team1_score
        stats[row.team1]["balls_for"] += team1_balls
        stats[row.team1]["runs_against"] += row.team2_score
        stats[row.team1]["balls_against"] += team2_balls
        stats[row.team2]["runs_for"] += row.team2_score
        stats[row.team2]["balls_for"] += team2_balls
        stats[row.team2]["runs_against"] += row.team1_score
        stats[row.team2]["balls_against"] += team1_balls
    out = {}
    for team, s in stats.items():
        if s["balls_for"] and s["balls_against"]:
            out[team] = round(6 * s["runs_for"] / s["balls_for"] - 6 * s["runs_against"] / s["balls_against"], 3)
    return out


def head_to_head_matrix(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Build matrix where cells represent wins by row team over column team.

    Args:
        matches_df: Match results table.

    Returns:
        Head-to-head win matrix.
    """
    _require_columns(matches_df, {"team1", "team2", "winner"})
    teams = sorted(set(matches_df["team1"]).union(matches_df["team2"]))
    matrix = pd.DataFrame(0, index=teams, columns=teams, dtype=int)
    for row in matches_df.itertuples(index=False):
        loser = row.team2 if row.winner == row.team1 else row.team1
        matrix.loc[row.winner, loser] += 1
    return matrix


def form_guide(matches_df: pd.DataFrame, last_n: int = 5) -> Dict[str, str]:
    """Return last N results per team as W/L strings.

    Args:
        matches_df: Match results table.
        last_n: Number of latest matches.

    Returns:
        Mapping from team to form string.
    """
    _require_columns(matches_df, {"team1", "team2", "winner", "date"})
    ordered = matches_df.sort_values("date")
    results: dict[str, list[str]] = {team: [] for team in sorted(set(ordered["team1"]).union(ordered["team2"]))}
    for row in ordered.itertuples(index=False):
        for team in [row.team1, row.team2]:
            results[team].append("W" if row.winner == team else "L")
    return {team: " ".join(values[-last_n:]) for team, values in results.items()}


def radar_metrics(batting_df: pd.DataFrame, bowling_df: pd.DataFrame) -> pd.DataFrame:
    """Compute normalized six-axis team radar metrics.

    Args:
        batting_df: Processed batting stats.
        bowling_df: Processed bowling stats.

    Returns:
        Long-form radar metric table.
    """
    _require_columns(batting_df, {"team", "runs", "average", "strike_rate"})
    _require_columns(bowling_df, {"team", "economy", "wickets", "dot_ball_pct"})
    bat = batting_df.groupby("team", as_index=False).agg(batting_avg=("average", "mean"), batting_sr=("strike_rate", "mean"), runs=("runs", "sum"))
    bowl = bowling_df.groupby("team", as_index=False).agg(bowling_economy=("economy", "mean"), wickets=("wickets", "sum"), dots=("dot_ball_pct", "mean"))
    df = bat.merge(bowl, on="team", how="outer").fillna(0)
    df["powerplay"] = 0.55 * df["batting_sr"] + 0.45 * df["dots"]
    df["death_overs"] = 0.60 * df["wickets"] - 2.0 * df["bowling_economy"]
    df["consistency"] = df["runs"] / df["runs"].max() * 100
    df["fielding"] = 55 + (df["wickets"] / df["wickets"].max() * 35)
    metrics = {
        "batting_avg": True,
        "bowling_economy": False,
        "fielding": True,
        "powerplay": True,
        "death_overs": True,
        "consistency": True,
    }
    rows = []
    for metric, higher_is_better in metrics.items():
        series = df[metric].astype(float)
        min_val, max_val = float(series.min()), float(series.max())
        denom = max(max_val - min_val, 1e-9)
        score = 100 * (series - min_val) / denom if higher_is_better else 100 * (max_val - series) / denom
        for team, value in zip(df["team"], score):
            rows.append({"team": team, "metric": metric, "score": round(float(value), 2)})
    return pd.DataFrame(rows)
