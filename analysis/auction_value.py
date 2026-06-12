"""Auction value analytics for PSL 2026."""
from __future__ import annotations

import pandas as pd

from config import AUCTION_TIERS


def _require_columns(df: pd.DataFrame, columns: set[str]) -> None:
    """Validate required columns."""
    missing = columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")


def performance_score(batting_df: pd.DataFrame, bowling_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate composite player performance score.

    Args:
        batting_df: Player batting stats.
        bowling_df: Player bowling stats.

    Returns:
        Player performance score table.
    """
    _require_columns(batting_df, {"player", "team", "runs", "strike_rate", "fours", "sixes"})
    _require_columns(bowling_df, {"player", "team", "wickets", "economy", "dot_ball_pct"})
    bat = batting_df[["player", "team", "runs", "strike_rate", "fours", "sixes"]].copy()
    bowl = bowling_df[["player", "team", "wickets", "economy", "dot_ball_pct"]].copy()
    df = bat.merge(bowl, on=["player", "team"], how="outer").fillna(0)
    df["batting_score"] = df["runs"] * 0.55 + df["strike_rate"] * 0.28 + df["fours"] * 1.2 + df["sixes"] * 2.4
    df["bowling_score"] = df["wickets"] * 22 + df["dot_ball_pct"] * 1.4 - df["economy"] * 4.0
    df["performance_score"] = (df["batting_score"].clip(lower=0) + df["bowling_score"].clip(lower=0)).round(2)
    return df.sort_values("performance_score", ascending=False)


def value_for_money(performance_df: pd.DataFrame, auction_df: pd.DataFrame) -> pd.DataFrame:
    """Rank players by performance score per crore rupee.

    Args:
        performance_df: Composite performance scores.
        auction_df: Auction prices and categories.

    Returns:
        Value-for-money rankings.
    """
    _require_columns(performance_df, {"player", "team", "performance_score"})
    _require_columns(auction_df, {"player", "team", "category", "auction_price_crore"})
    df = performance_df.merge(auction_df, on=["player", "team"], how="left")
    df["auction_price_crore"] = df["auction_price_crore"].fillna(df["category"].map(AUCTION_TIERS)).fillna(1.0)
    df["value_score"] = (df["performance_score"] / df["auction_price_crore"].clip(lower=0.1)).round(2)
    return df.sort_values("value_score", ascending=False)


def budget_utilization(squad_df: pd.DataFrame, auction_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-team auction spending by category.

    Args:
        squad_df: Squad/player metadata.
        auction_df: Auction data.

    Returns:
        Team-category spending table.
    """
    _require_columns(auction_df, {"team", "category", "auction_price_crore"})
    out = auction_df.groupby(["team", "category"], as_index=False).agg(
        players=("player", "count"),
        spend_crore=("auction_price_crore", "sum"),
    )
    total = out.groupby("team")["spend_crore"].transform("sum")
    out["budget_share_pct"] = (100 * out["spend_crore"] / total.clip(lower=0.1)).round(2)
    return out.sort_values(["team", "spend_crore"], ascending=[True, False])
