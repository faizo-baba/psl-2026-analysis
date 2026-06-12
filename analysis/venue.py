"""Venue-wise PSL 2026 analysis utilities."""
from __future__ import annotations

import pandas as pd

from config import BOWLING_STYLE_TYPES, PLAYERS, VENUE_PROFILES


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate DataFrame columns."""
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def venue_summary(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Create venue cards: match count and average innings scores.

    Args:
        matches_df: Match results table.

    Returns:
        Venue summary table.
    """
    _require_columns(matches_df, {"venue", "team1_score", "team2_score", "batting_first", "batting_second", "team1", "winner"})
    rows = []
    for venue, group in matches_df.groupby("venue"):
        first_scores = group.apply(lambda r: r.team1_score if r.batting_first == r.team1 else r.team2_score, axis=1)
        second_scores = group.apply(lambda r: r.team2_score if r.batting_second == r.team2 else r.team1_score, axis=1)
        rows.append(
            {
                "venue": venue,
                "matches": len(group),
                "avg_1st_innings_score": round(first_scores.mean(), 2),
                "avg_2nd_innings_score": round(second_scores.mean(), 2),
                "avg_total_runs": round((group["team1_score"] + group["team2_score"]).mean(), 2),
                "chasing_win_pct": round(100 * (group["winner"] == group["batting_second"]).mean(), 2),
                "pitch_type": VENUE_PROFILES.get(venue, {}).get("type", "Unknown"),
            }
        )
    return pd.DataFrame(rows).sort_values("matches", ascending=False)


def chasing_stats(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate bat-first vs chase win rates overall and by venue.

    Args:
        matches_df: Match results table.

    Returns:
        Venue-level chase/defend win rates.
    """
    _require_columns(matches_df, {"venue", "winner", "batting_first", "batting_second"})
    out = matches_df.groupby("venue", as_index=False).agg(
        matches=("match_id", "count"),
        chasing_wins=("winner", lambda s: int((s == matches_df.loc[s.index, "batting_second"]).sum())),
        defending_wins=("winner", lambda s: int((s == matches_df.loc[s.index, "batting_first"]).sum())),
    )
    out["chasing_win_pct"] = (100 * out["chasing_wins"] / out["matches"].clip(lower=1)).round(2)
    out["defending_win_pct"] = (100 * out["defending_wins"] / out["matches"].clip(lower=1)).round(2)
    return out


def _bowler_type_map() -> dict[str, str]:
    """Build a bowler pace/spin map from configured player styles."""
    mapping = {}
    for team_players in PLAYERS.values():
        for player, _role, _nat, style, _status in team_players:
            bowling_code = style.split("/")[-1] if "/" in style else ""
            mapping[player] = BOWLING_STYLE_TYPES.get(bowling_code, "Unknown")
    return mapping


def venue_pitch_type(ball_df: pd.DataFrame) -> pd.DataFrame:
    """Estimate pace-vs-spin wicket ratio per venue.

    Args:
        ball_df: Ball-by-ball data.

    Returns:
        Venue pitch behavior table.
    """
    _require_columns(ball_df, {"venue", "bowler", "wicket", "total_runs", "is_legal"})
    df = ball_df.copy()
    df["bowler_type"] = df["bowler"].map(_bowler_type_map()).fillna("Unknown")
    wickets = df[df["wicket"].astype(bool)].groupby(["venue", "bowler_type"], as_index=False).size()
    pivot = wickets.pivot(index="venue", columns="bowler_type", values="size").fillna(0).reset_index()
    for col in ["Pace", "Spin"]:
        if col not in pivot.columns:
            pivot[col] = 0
    pivot["pace_spin_wicket_ratio"] = (pivot["Pace"] / pivot["Spin"].replace(0, 1)).round(2)
    runs = df.groupby("venue", as_index=False).agg(avg_runs_per_ball=("total_runs", "mean"))
    return pivot.merge(runs, on="venue", how="left")
