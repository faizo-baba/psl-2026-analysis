"""Unit tests for PSL 2026 analysis modules."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analysis.auction_value import budget_utilization, performance_score, value_for_money
from analysis.batting import compute_batting_stats, consistency_index, impact_score, partnership_extractor, phase_batting_stats
from analysis.bowling import compute_bowling_stats, death_specialist_rank, dot_ball_percentage, phase_bowling_stats, wicket_type_breakdown
from analysis.phases import over_progression, team_phase_summary
from analysis.team import compute_points_table, head_to_head_matrix, radar_metrics
from analysis.venue import chasing_stats, venue_pitch_type, venue_summary


def _load(name: str, processed: bool = False) -> pd.DataFrame:
    """Load a test dataset."""
    folder = ROOT / "data" / ("processed" if processed else "raw")
    return pd.read_csv(folder / name)


def test_tournament_data_integrity() -> None:
    """Validate generated tournament shape and known PSL 2026 facts."""
    matches = _load("matches.csv")
    batting = _load("batting_stats.csv", processed=True)
    bowling = _load("bowling_stats.csv", processed=True)
    assert len(matches) == 44
    assert matches.iloc[-1]["winner"] == "PZ"
    assert matches.iloc[-1]["win_margin"] == 5
    assert int(batting.loc[batting["player"] == "Babar Azam", "runs"].iat[0]) == 588
    assert int(batting.loc[batting["player"] == "Kusal Mendis", "runs"].iat[0]) == 550
    assert int(bowling.loc[bowling["player"] == "Sufiyan Muqeem", "wickets"].iat[0]) == 22


def test_batting_module_outputs() -> None:
    """Test batting module functions."""
    balls = _load("ball_by_ball.csv")
    stats = compute_batting_stats(balls)
    assert {"player", "runs", "strike_rate"}.issubset(stats.columns)
    assert not phase_batting_stats(balls).empty
    assert "impact_score" in impact_score(stats).columns
    assert not consistency_index(balls).empty
    assert not partnership_extractor(balls).empty


def test_bowling_module_outputs() -> None:
    """Test bowling module functions."""
    balls = _load("ball_by_ball.csv")
    stats = compute_bowling_stats(balls)
    assert {"player", "wickets", "economy"}.issubset(stats.columns)
    assert not phase_bowling_stats(balls).empty
    assert not death_specialist_rank(balls).empty
    assert not dot_ball_percentage(balls).empty
    assert not wicket_type_breakdown(balls).empty


def test_team_and_phase_outputs() -> None:
    """Test team and phase analytics."""
    matches = _load("matches.csv")
    balls = _load("ball_by_ball.csv")
    batting = _load("batting_stats.csv", processed=True)
    bowling = _load("bowling_stats.csv", processed=True)
    assert len(compute_points_table(matches)) == 8
    assert head_to_head_matrix(matches).shape == (8, 8)
    assert not radar_metrics(batting, bowling).empty
    assert not team_phase_summary(balls).empty
    assert not over_progression(balls).empty


def test_venue_and_auction_outputs() -> None:
    """Test venue and auction-value analytics."""
    matches = _load("matches.csv")
    balls = _load("ball_by_ball.csv")
    batting = _load("batting_stats.csv", processed=True)
    bowling = _load("bowling_stats.csv", processed=True)
    auction = _load("auction.csv")
    squads = _load("squads.csv")
    assert not venue_summary(matches).empty
    assert not chasing_stats(matches).empty
    assert not venue_pitch_type(balls).empty
    perf = performance_score(batting, bowling)
    assert not value_for_money(perf, auction).empty
    assert not budget_utilization(squads, auction).empty
