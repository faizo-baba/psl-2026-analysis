"""Batting analytics functions for PSL 2026."""
from __future__ import annotations

import logging
from typing import Dict

import pandas as pd

LOGGER = logging.getLogger(__name__)
DEFAULT_CONSISTENCY_THRESHOLD = 30


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate required DataFrame columns.

    Args:
        df: DataFrame to validate.
        columns: Required column names.

    Raises:
        ValueError: If a required column is missing.
    """
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def compute_batting_stats(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Compute full aggregated batting statistics from ball-by-ball data.

    Args:
        ball_df: Ball-by-ball DataFrame.

    Returns:
        Player-level batting statistics.
    """
    _require_columns(ball_df, {"match_id", "innings", "batsman", "batting_team", "batsman_runs", "is_legal", "wicket_player"})
    legal = ball_df[ball_df["is_legal"].astype(bool)].copy()
    innings = legal.groupby(["match_id", "innings", "batsman", "batting_team"], as_index=False).agg(
        runs=("batsman_runs", "sum"),
        balls_faced=("is_legal", "sum"),
        fours=("batsman_runs", lambda s: int((s == 4).sum())),
        sixes=("batsman_runs", lambda s: int((s == 6).sum())),
        out=("wicket_player", lambda s: int((s.astype(str) != "").any())),
    )
    if innings.empty:
        return pd.DataFrame()
    rows = []
    for player, group in innings.groupby("batsman"):
        runs = int(group["runs"].sum())
        balls = int(group["balls_faced"].sum())
        outs = int(group["out"].sum())
        rows.append(
            {
                "player": player,
                "team": group["batting_team"].mode().iat[0],
                "matches": int(group["match_id"].nunique()),
                "innings": int(len(group)),
                "runs": runs,
                "balls_faced": balls,
                "average": round(runs / outs, 2) if outs else float(runs),
                "strike_rate": round(100 * runs / balls, 2) if balls else 0.0,
                "highest_score": int(group["runs"].max()),
                "fifties": int(((group["runs"] >= 50) & (group["runs"] < 100)).sum()),
                "hundreds": int((group["runs"] >= 100).sum()),
                "fours": int(group["fours"].sum()),
                "sixes": int(group["sixes"].sum()),
                "duck": int(((group["runs"] == 0) & (group["out"] == 1)).sum()),
                "not_outs": int(len(group) - outs),
            }
        )
    return pd.DataFrame(rows).sort_values("runs", ascending=False).reset_index(drop=True)


def phase_batting_stats(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Compute player batting runs by innings phase.

    Args:
        ball_df: Ball-by-ball DataFrame with phase column.

    Returns:
        Player x phase batting summary.
    """
    _require_columns(ball_df, {"batsman", "batting_team", "phase", "batsman_runs", "is_legal"})
    phase = ball_df[ball_df["is_legal"].astype(bool)].groupby(["batsman", "batting_team", "phase"], as_index=False).agg(
        runs=("batsman_runs", "sum"),
        balls=("is_legal", "sum"),
        boundaries=("batsman_runs", lambda s: int(((s == 4) | (s == 6)).sum())),
    )
    phase["strike_rate"] = (100 * phase["runs"] / phase["balls"].clip(lower=1)).round(2)
    return phase.rename(columns={"batsman": "player", "batting_team": "team"})


def impact_score(stats_df: pd.DataFrame) -> pd.DataFrame:
    """Add a custom batting impact score.

    Formula: runs × strike-rate / 100, with small boundary and milestone bonuses.

    Args:
        stats_df: Batting statistics DataFrame.

    Returns:
        DataFrame with impact_score column.
    """
    _require_columns(stats_df, {"runs", "strike_rate", "fours", "sixes", "fifties", "hundreds"})
    df = stats_df.copy()
    df["impact_score"] = (
        df["runs"] * df["strike_rate"] / 100
        + df["fours"] * 1.5
        + df["sixes"] * 3.0
        + df["fifties"] * 8.0
        + df["hundreds"] * 18.0
    ).round(2)
    return df.sort_values("impact_score", ascending=False)


def consistency_index(ball_df: pd.DataFrame, threshold: int = DEFAULT_CONSISTENCY_THRESHOLD) -> pd.DataFrame:
    """Calculate percentage of innings above a run threshold.

    Args:
        ball_df: Ball-by-ball DataFrame.
        threshold: Runs threshold for a consistent innings.

    Returns:
        Player-level consistency DataFrame.
    """
    _require_columns(ball_df, {"match_id", "innings", "batsman", "batting_team", "batsman_runs"})
    innings = ball_df.groupby(["match_id", "innings", "batsman", "batting_team"], as_index=False).agg(runs=("batsman_runs", "sum"))
    out = innings.groupby(["batsman", "batting_team"], as_index=False).agg(
        innings=("runs", "count"),
        above_threshold=("runs", lambda s: int((s >= threshold).sum())),
        average_innings_score=("runs", "mean"),
    )
    out["consistency_index"] = (100 * out["above_threshold"] / out["innings"].clip(lower=1)).round(2)
    return out.rename(columns={"batsman": "player", "batting_team": "team"}).sort_values("consistency_index", ascending=False)


def partnership_extractor(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Extract batting partnerships from ball-by-ball data.

    This function reconstructs partnerships using wicket boundaries and current
    batsman names. Non-striker is approximated from the next distinct batsman in
    the innings when explicit striker/non-striker columns are unavailable.

    Args:
        ball_df: Ball-by-ball DataFrame.

    Returns:
        Partnership summary table.
    """
    _require_columns(ball_df, {"match_id", "innings", "batting_team", "batsman", "total_runs", "wicket"})
    records = []
    for (match_id, innings), group in ball_df.sort_values(["match_id", "innings", "over", "ball"]).groupby(["match_id", "innings"]):
        wicket_no = 1
        start_ball = 0
        current_runs = 0
        batters: list[str] = []
        for i, row in enumerate(group.itertuples(index=False), 1):
            current_runs += int(row.total_runs)
            if row.batsman not in batters:
                batters.append(row.batsman)
            if bool(row.wicket) or i == len(group):
                pair = batters[-2:] if len(batters) >= 2 else batters
                records.append(
                    {
                        "match_id": match_id,
                        "innings": innings,
                        "team": row.batting_team,
                        "wicket": wicket_no,
                        "batters": " / ".join(pair),
                        "runs": current_runs,
                        "balls": i - start_ball,
                    }
                )
                wicket_no += 1
                start_ball = i
                current_runs = 0
    return pd.DataFrame(records).sort_values("runs", ascending=False).reset_index(drop=True)
