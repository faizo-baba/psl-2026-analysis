"""Bowling analytics functions for PSL 2026."""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

LOGGER = logging.getLogger(__name__)
NON_BOWLER_WICKET_TYPES = {"run out", "retired hurt", "obstructing the field"}
DEATH_START_OVER = 15
POWERPLAY_END_OVER = 5


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate DataFrame schema."""
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def compute_bowling_stats(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Compute full bowling statistics from ball-by-ball data.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Bowler-level aggregated statistics.
    """
    _require_columns(ball_df, {"match_id", "innings", "bowler", "bowling_team", "total_runs", "is_legal", "wicket", "wicket_type"})
    legal = ball_df[ball_df["is_legal"].astype(bool)].copy()
    legal["bowler_wicket"] = legal["wicket"].astype(bool) & ~legal["wicket_type"].isin(NON_BOWLER_WICKET_TYPES)
    innings = legal.groupby(["match_id", "innings", "bowler", "bowling_team"], as_index=False).agg(
        balls=("is_legal", "sum"),
        runs_conceded=("total_runs", "sum"),
        wickets=("bowler_wicket", "sum"),
        dots=("total_runs", lambda s: int((s == 0).sum())),
    )
    rows = []
    for bowler, group in innings.groupby("bowler"):
        balls = int(group["balls"].sum())
        overs = balls / 6
        runs = int(group["runs_conceded"].sum())
        wickets = int(group["wickets"].sum())
        best = group.sort_values(["wickets", "runs_conceded"], ascending=[False, True]).iloc[0]
        rows.append(
            {
                "player": bowler,
                "team": group["bowling_team"].mode().iat[0],
                "matches": int(group["match_id"].nunique()),
                "innings": int(len(group)),
                "overs": round(overs, 1),
                "wickets": wickets,
                "runs_conceded": runs,
                "economy": round(runs / overs, 2) if overs else 0.0,
                "average": round(runs / wickets, 2) if wickets else np.nan,
                "strike_rate": round(balls / wickets, 2) if wickets else np.nan,
                "best_bowling": f"{int(best['wickets'])}/{int(best['runs_conceded'])}",
                "four_wickets": int((group["wickets"] >= 4).sum()),
                "five_wickets": int((group["wickets"] >= 5).sum()),
                "dot_ball_pct": round(100 * group["dots"].sum() / max(1, balls), 2),
            }
        )
    return pd.DataFrame(rows).sort_values("wickets", ascending=False).reset_index(drop=True)


def phase_bowling_stats(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Compute phase-wise economy and wickets by bowler.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Bowler phase summary table.
    """
    _require_columns(ball_df, {"bowler", "bowling_team", "phase", "total_runs", "is_legal", "wicket", "wicket_type"})
    legal = ball_df[ball_df["is_legal"].astype(bool)].copy()
    legal["bowler_wicket"] = legal["wicket"].astype(bool) & ~legal["wicket_type"].isin(NON_BOWLER_WICKET_TYPES)
    out = legal.groupby(["bowler", "bowling_team", "phase"], as_index=False).agg(
        balls=("is_legal", "sum"),
        runs_conceded=("total_runs", "sum"),
        wickets=("bowler_wicket", "sum"),
        dots=("total_runs", lambda s: int((s == 0).sum())),
    )
    out["economy"] = (6 * out["runs_conceded"] / out["balls"].clip(lower=1)).round(2)
    out["dot_ball_pct"] = (100 * out["dots"] / out["balls"].clip(lower=1)).round(2)
    return out.rename(columns={"bowler": "player", "bowling_team": "team"})


def death_specialist_rank(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Rank bowlers on death-over effectiveness.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Ranking with composite death_score.
    """
    _require_columns(ball_df, {"over", "bowler", "bowling_team", "total_runs", "is_legal", "wicket"})
    death = ball_df[(ball_df["over"] >= DEATH_START_OVER) & (ball_df["is_legal"].astype(bool))].copy()
    if death.empty:
        return pd.DataFrame()
    grouped = death.groupby(["bowler", "bowling_team"], as_index=False).agg(
        balls=("is_legal", "sum"),
        runs_conceded=("total_runs", "sum"),
        wickets=("wicket", "sum"),
        dots=("total_runs", lambda s: int((s == 0).sum())),
    )
    grouped["economy"] = 6 * grouped["runs_conceded"] / grouped["balls"].clip(lower=1)
    grouped["death_score"] = (grouped["wickets"] * 18 + grouped["dots"] * 1.2 - grouped["economy"] * 4).round(2)
    return grouped.rename(columns={"bowler": "player", "bowling_team": "team"}).sort_values("death_score", ascending=False)


def dot_ball_percentage(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate dot-ball percentage by bowler.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Bowler dot-ball leaderboard.
    """
    _require_columns(ball_df, {"bowler", "bowling_team", "total_runs", "is_legal"})
    legal = ball_df[ball_df["is_legal"].astype(bool)]
    out = legal.groupby(["bowler", "bowling_team"], as_index=False).agg(
        balls=("is_legal", "sum"),
        dots=("total_runs", lambda s: int((s == 0).sum())),
    )
    out["dot_ball_pct"] = (100 * out["dots"] / out["balls"].clip(lower=1)).round(2)
    return out.rename(columns={"bowler": "player", "bowling_team": "team"}).sort_values("dot_ball_pct", ascending=False)


def wicket_type_breakdown(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Analyze dismissal type distribution by bowler.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Wicket type count table.
    """
    _require_columns(ball_df, {"bowler", "bowling_team", "wicket", "wicket_type"})
    wickets = ball_df[ball_df["wicket"].astype(bool) & (ball_df["wicket_type"].astype(str) != "")]
    if wickets.empty:
        return pd.DataFrame(columns=["player", "team", "wicket_type", "wickets"])
    return wickets.groupby(["bowler", "bowling_team", "wicket_type"], as_index=False).size().rename(
        columns={"bowler": "player", "bowling_team": "team", "size": "wickets"}
    ).sort_values("wickets", ascending=False)
