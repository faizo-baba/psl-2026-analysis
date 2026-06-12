"""Powerplay, middle-over and death-over analysis utilities."""
from __future__ import annotations

import pandas as pd

PHASE_ORDER = ["Powerplay", "Middle", "Death"]


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate required columns."""
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def team_phase_summary(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize batting and bowling output by team and phase.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Team phase summary.
    """
    _require_columns(ball_df, {"batting_team", "bowling_team", "phase", "total_runs", "is_legal", "wicket"})
    batting = ball_df.groupby(["batting_team", "phase"], as_index=False).agg(
        runs=("total_runs", "sum"), balls=("is_legal", "sum"), wickets_lost=("wicket", "sum")
    ).rename(columns={"batting_team": "team"})
    bowling = ball_df.groupby(["bowling_team", "phase"], as_index=False).agg(
        runs_conceded=("total_runs", "sum"), balls_bowled=("is_legal", "sum"), wickets_taken=("wicket", "sum")
    ).rename(columns={"bowling_team": "team"})
    out = batting.merge(bowling, on=["team", "phase"], how="outer").fillna(0)
    out["run_rate"] = (6 * out["runs"] / out["balls"].clip(lower=1)).round(2)
    out["economy"] = (6 * out["runs_conceded"] / out["balls_bowled"].clip(lower=1)).round(2)
    out["phase"] = pd.Categorical(out["phase"], categories=PHASE_ORDER, ordered=True)
    return out.sort_values(["team", "phase"])


def over_progression(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate average runs per over by team.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Team-over run progression table.
    """
    _require_columns(ball_df, {"match_id", "innings", "batting_team", "over", "total_runs"})
    over_runs = ball_df.groupby(["match_id", "innings", "batting_team", "over"], as_index=False).agg(runs=("total_runs", "sum"))
    out = over_runs.groupby(["batting_team", "over"], as_index=False).agg(avg_runs=("runs", "mean"), median_runs=("runs", "median"))
    return out.rename(columns={"batting_team": "team"})


def phase_win_correlation(ball_df: pd.DataFrame, matches_df: pd.DataFrame) -> pd.DataFrame:
    """Relate phase dominance to match wins.

    Args:
        ball_df: Ball-by-ball data.
        matches_df: Match results table.

    Returns:
        Phase net runs by team innings with win flag.
    """
    _require_columns(matches_df, {"match_id", "winner"})
    phase = ball_df.groupby(["match_id", "batting_team", "phase"], as_index=False).agg(runs=("total_runs", "sum"), wickets=("wicket", "sum"))
    phase = phase.merge(matches_df[["match_id", "winner"]], on="match_id", how="left")
    phase["won_match"] = phase["batting_team"] == phase["winner"]
    return phase.rename(columns={"batting_team": "team"})
