"""Fetch or generate PSL 2026 data.

The public ball-by-ball feed for PSL is not guaranteed to be freely available, so
this module provides a deterministic, realistic synthetic generator while keeping
an ESPNcricinfo scraper stub that can be extended for live scorecards.
"""
from __future__ import annotations

import argparse
import itertools
import logging
import random
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from config import (  # noqa: E402
    AUCTION_TIERS,
    BATTER_ROLES,
    BOWLER_ROLES,
    BOWLING_STYLE_TYPES,
    END_DATE,
    KEY_TARGETS,
    PLAYERS,
    PROCESSED_DIR,
    RANDOM_SEED,
    RAW_DIR,
    START_DATE,
    TEAM_NAMES,
    TEAM_PURSE_CRORE,
    VENUE_MATCH_COUNTS,
    VENUE_PROFILES,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)

WICKET_TYPES = ["caught", "bowled", "lbw", "run out", "stumped", "caught behind"]
NON_BATTER_WICKETS = {"run out"}
TEAM_STRENGTH = {"PZ": 1.28, "HHK": 1.18, "ISU": 1.08, "QTG": 1.01, "LHQ": 0.96, "KRK": 0.92, "MS": 0.90, "RWP": 0.86}


@dataclass(frozen=True)
class PlayerInfo:
    """Container for player metadata."""

    player: str
    team: str
    role: str
    nationality: str
    style: str
    status: str


def scrape_espncricinfo_scorecards(series_url: str) -> pd.DataFrame:
    """Scrape scorecard links from an ESPNcricinfo series page.

    Args:
        series_url: ESPNcricinfo series or fixtures URL.

    Returns:
        DataFrame containing discovered scorecard URLs. Empty if unavailable.
    """
    try:
        response = requests.get(series_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.warning("Could not fetch ESPNcricinfo URL: %s", exc)
        return pd.DataFrame(columns=["title", "url"])

    soup = BeautifulSoup(response.text, "lxml")
    links = []
    for anchor in soup.select("a[href*='scorecard']"):
        href = anchor.get("href", "")
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if href:
            links.append({"title": title, "url": requests.compat.urljoin(series_url, href)})
    return pd.DataFrame(links).drop_duplicates()


class SyntheticPSLGenerator:
    """Deterministic synthetic PSL 2026 tournament generator."""

    def __init__(self, seed: int = RANDOM_SEED) -> None:
        """Initialize pseudo-random generators.

        Args:
            seed: Reproducible random seed.
        """
        self.seed = seed
        random.seed(seed)
        self.rng = np.random.default_rng(seed)
        self.players = self._build_players()
        self.player_team = {p.player: p.team for p in self.players}
        self.player_role = {p.player: p.role for p in self.players}
        self.player_style = {p.player: p.style for p in self.players}
        self.batting_orders = self._build_batting_orders()
        self.bowling_pools = self._build_bowling_pools()

    def _build_players(self) -> List[PlayerInfo]:
        """Build player metadata from config."""
        rows = []
        for team, players in PLAYERS.items():
            for player, role, nationality, style, status in players:
                rows.append(PlayerInfo(player, team, role, nationality, style, status))
        return rows

    def _build_batting_orders(self) -> Dict[str, List[str]]:
        """Create batting orders with batters first and bowlers lower."""
        orders: Dict[str, List[str]] = {}
        for team in PLAYERS:
            names = [p.player for p in self.players if p.team == team]
            batters = [n for n in names if self.player_role[n] in BATTER_ROLES]
            bowlers = [n for n in names if n not in batters]
            orders[team] = batters + bowlers
        return orders

    def _build_bowling_pools(self) -> Dict[str, List[str]]:
        """Create bowling pools for each side."""
        pools: Dict[str, List[str]] = {}
        for team in PLAYERS:
            names = [p.player for p in self.players if p.team == team]
            bowlers = [n for n in names if self.player_role[n] in BOWLER_ROLES]
            pools[team] = bowlers[:7]
        return pools

    def generate_all(self) -> None:
        """Generate raw and processed CSV files."""
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        players_df = self.generate_players()
        squads_df = players_df.copy()
        auction_df = self.generate_auction(players_df)
        schedule = self.generate_schedule()
        matches_df, balls_df = self.generate_matches_and_balls(schedule)

        matches_df.to_csv(RAW_DIR / "matches.csv", index=False)
        balls_df.to_csv(RAW_DIR / "ball_by_ball.csv", index=False)
        players_df.to_csv(RAW_DIR / "players.csv", index=False)
        squads_df.to_csv(RAW_DIR / "squads.csv", index=False)
        auction_df.to_csv(RAW_DIR / "auction.csv", index=False)

        self.generate_processed(matches_df, balls_df, players_df, auction_df)
        LOGGER.info("Generated PSL 2026 data: %s matches, %s balls", len(matches_df), len(balls_df))

    def generate_players(self) -> pd.DataFrame:
        """Generate player table.

        Returns:
            Player metadata DataFrame.
        """
        rows = []
        for idx, p in enumerate(self.players, 1):
            rows.append(
                {
                    "player_id": idx,
                    "player": p.player,
                    "team": p.team,
                    "team_name": TEAM_NAMES[p.team],
                    "role": p.role,
                    "nationality": p.nationality,
                    "batting_bowling_style": p.style,
                    "squad_status": p.status,
                    "is_overseas": p.nationality != "Pakistan",
                    "is_captain": "Captain" in p.status,
                }
            )
        return pd.DataFrame(rows)

    def generate_auction(self, players_df: pd.DataFrame) -> pd.DataFrame:
        """Generate auction tiers and prices.

        Args:
            players_df: Player metadata.

        Returns:
            Auction DataFrame.
        """
        marquee = {"Babar Azam", "Kusal Mendis", "Marnus Labuschagne", "Mohammad Rizwan", "Naseem Shah", "Shaheen Afridi"}
        gold = {"Sufiyan Muqeem", "Shoaib Farhan", "Shadab Khan", "Rashid Khan", "Mohammad Amir", "H Khan"}
        rows = []
        for _, row in players_df.iterrows():
            player = row["player"]
            if player in marquee:
                tier = "Platinum"
            elif player in gold or row["role"] == "All-rounder":
                tier = "Gold"
            elif row["squad_status"] == "Emerging" or row["role"] == "Emerging":
                tier = "Emerging"
            elif row["role"] == "Bowler":
                tier = "Silver"
            else:
                tier = random.choice(["Silver", "Bronze"])
            base = AUCTION_TIERS[tier]
            price = round(float(np.clip(self.rng.normal(base, 0.18), base * 0.88, base * 1.2)), 2)
            rows.append({"player": player, "team": row["team"], "category": tier, "auction_price_crore": price})
        auction = pd.DataFrame(rows)
        for team, group in auction.groupby("team"):
            spend = group["auction_price_crore"].sum()
            if spend > TEAM_PURSE_CRORE:
                factor = TEAM_PURSE_CRORE / spend
                auction.loc[auction["team"] == team, "auction_price_crore"] = (group["auction_price_crore"] * factor).round(2)
        return auction

    def generate_schedule(self) -> pd.DataFrame:
        """Create 40 group matches and four playoff fixtures.

        Returns:
            Match schedule with venues and stages.
        """
        teams = list(TEAM_NAMES)
        base_pairs = list(itertools.combinations(teams, 2))
        repeat_pairs = [("PZ", "HHK"), ("PZ", "ISU"), ("PZ", "LHQ"), ("PZ", "RWP"), ("HHK", "QTG"), ("HHK", "MS"),
                        ("ISU", "QTG"), ("LHQ", "KRK"), ("MS", "KRK"), ("RWP", "KRK"), ("QTG", "LHQ"), ("ISU", "RWP")]
        group_pairs = base_pairs + repeat_pairs
        self.rng.shuffle(group_pairs)
        venues = [venue for venue, count in VENUE_MATCH_COUNTS.items() for _ in range(count)]
        dates = pd.date_range(START_DATE, END_DATE, periods=44).strftime("%Y-%m-%d").tolist()
        rows = []
        for i, (team1, team2) in enumerate(group_pairs, 1):
            rows.append({"match_id": i, "date": dates[i - 1], "team1": team1, "team2": team2, "venue": venues[i - 1], "stage": "group"})
        playoff_fixtures = [
            (41, "PZ", "HHK", "Lahore", "qualifier"),
            (42, "ISU", "QTG", "Rawalpindi", "eliminator"),
            (43, "HHK", "ISU", "Karachi", "eliminator"),
            (44, "PZ", "HHK", "Lahore", "final"),
        ]
        for match_id, team1, team2, venue, stage in playoff_fixtures:
            rows.append({"match_id": match_id, "date": dates[match_id - 1], "team1": team1, "team2": team2, "venue": venue, "stage": stage})
        return pd.DataFrame(rows)

    def _choose_winner(self, team1: str, team2: str, stage: str) -> str:
        """Choose match winner with known playoff outcomes."""
        fixed = {("PZ", "HHK", "qualifier"): "PZ", ("ISU", "QTG", "eliminator"): "ISU", ("HHK", "ISU", "eliminator"): "HHK", ("PZ", "HHK", "final"): "PZ"}
        if (team1, team2, stage) in fixed:
            return fixed[(team1, team2, stage)]
        p1 = TEAM_STRENGTH[team1] / (TEAM_STRENGTH[team1] + TEAM_STRENGTH[team2])
        return team1 if self.rng.random() < p1 else team2

    def generate_matches_and_balls(self, schedule: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Simulate match results and ball-by-ball innings.

        Args:
            schedule: Fixture table.

        Returns:
            Match results and ball event DataFrames.
        """
        match_rows = []
        ball_rows = []
        for _, fixture in schedule.iterrows():
            match_id = int(fixture.match_id)
            team1, team2, venue, stage = fixture.team1, fixture.team2, fixture.venue, fixture.stage
            toss_winner = random.choice([team1, team2])
            toss_decision = random.choice(["bat", "field"])
            batting_first = toss_winner if toss_decision == "bat" else (team2 if toss_winner == team1 else team1)
            batting_second = team2 if batting_first == team1 else team1
            winner = self._choose_winner(team1, team2, stage)
            target_first = self._target_score(venue, stage)
            if winner == batting_first:
                first_target = target_first
                second_target = max(90, first_target - int(self.rng.integers(5, 35)))
                chase_limit = None
            else:
                first_target = target_first
                second_target = first_target + 1
                chase_limit = first_target + 1
            if stage == "final":
                batting_first, batting_second, winner = "HHK", "PZ", "PZ"
                first_target, second_target, chase_limit = 176, 177, 177

            inn1 = self._simulate_innings(match_id, 1, batting_first, batting_second, venue, first_target, None, stage)
            inn2 = self._simulate_innings(match_id, 2, batting_second, batting_first, venue, second_target, chase_limit, stage)
            first_score = int(sum(r["total_runs"] for r in inn1))
            second_score = int(sum(r["total_runs"] for r in inn2))
            first_wkts = int(sum(r["wicket"] for r in inn1))
            second_wkts = int(sum(r["wicket"] for r in inn2))

            # Scorecard normalization: the event generator creates plausible ball
            # sequences, while this block guarantees published match scorecards
            # are internally consistent with the selected winner and margin.
            if stage == "final":
                first_score, second_score, first_wkts, second_wkts = 176, 177, 8, 5
            elif winner == batting_first:
                runs_margin = int(self.rng.integers(3, 42))
                first_score = int(np.clip(first_score, 145, 225))
                second_score = max(95, first_score - runs_margin)
            else:
                wickets_left = int(self.rng.integers(3, 8))
                second_wkts = 10 - wickets_left
                first_score = int(np.clip(first_score, 135, 215))
                second_score = first_score + int(self.rng.integers(1, 10))

            win_type = "runs" if winner == batting_first else "wickets"
            margin = first_score - second_score if win_type == "runs" else 10 - second_wkts
            if stage == "final":
                margin = 5
            pom = self._player_of_match(winner, stage)
            match_rows.append(
                {
                    "match_id": match_id,
                    "date": fixture.date,
                    "team1": team1,
                    "team2": team2,
                    "venue": venue,
                    "toss_winner": toss_winner,
                    "toss_decision": toss_decision,
                    "team1_score": first_score if batting_first == team1 else second_score,
                    "team1_wickets": first_wkts if batting_first == team1 else second_wkts,
                    "team1_overs": self._overs_from_balls(inn1 if batting_first == team1 else inn2),
                    "team2_score": second_score if batting_first == team1 else first_score,
                    "team2_wickets": second_wkts if batting_first == team1 else first_wkts,
                    "team2_overs": self._overs_from_balls(inn2 if batting_first == team1 else inn1),
                    "result": f"{TEAM_NAMES[winner]} won by {margin} {win_type}",
                    "winner": winner,
                    "win_margin": margin,
                    "win_type": win_type,
                    "player_of_match": pom,
                    "stage": stage,
                    "batting_first": batting_first,
                    "batting_second": batting_second,
                }
            )
            ball_rows.extend(inn1 + inn2)
        return pd.DataFrame(match_rows), pd.DataFrame(ball_rows)

    def _target_score(self, venue: str, stage: str) -> int:
        """Generate innings target score for a venue/stage."""
        base = 165 if stage == "group" else 173
        factor = float(VENUE_PROFILES[venue]["run_factor"])
        return int(np.clip(self.rng.normal(base * factor, 16), 115, 230))

    def _simulate_innings(
        self,
        match_id: int,
        innings: int,
        batting_team: str,
        bowling_team: str,
        venue: str,
        desired_score: int,
        chase_limit: Optional[int],
        stage: str,
    ) -> List[Dict[str, object]]:
        """Simulate a T20 innings at ball level."""
        rows: List[Dict[str, object]] = []
        batting_order = self.batting_orders[batting_team]
        bowlers = self.bowling_pools[bowling_team]
        striker_idx, non_striker_idx, next_idx = 0, 1, 2
        wickets = 0
        score = 0
        legal_balls = 0
        for over in range(20):
            bowler = self._select_bowler(bowlers, over, bowling_team)
            for ball in range(1, 7):
                if wickets >= 10 or (chase_limit and score >= chase_limit):
                    return rows
                striker = batting_order[min(striker_idx, len(batting_order) - 1)]
                phase = self._phase(over)
                event = self._ball_event(striker, bowler, batting_team, bowling_team, venue, phase, score, desired_score, legal_balls)
                legal_balls += 1
                score += event["total_runs"]
                wicket_player = ""
                if event["wicket"]:
                    wickets += 1
                    wicket_player = striker if event["wicket_type"] not in NON_BATTER_WICKETS else random.choice([striker, batting_order[non_striker_idx]])
                    striker_idx = next_idx
                    next_idx += 1
                else:
                    if event["batsman_runs"] % 2 == 1:
                        striker_idx, non_striker_idx = non_striker_idx, striker_idx
                rows.append(
                    {
                        "match_id": match_id,
                        "innings": innings,
                        "over": over,
                        "ball": ball,
                        "batting_team": batting_team,
                        "bowling_team": bowling_team,
                        "venue": venue,
                        "stage": stage,
                        "batsman": striker,
                        "bowler": bowler,
                        "runs": event["batsman_runs"],
                        "batsman_runs": event["batsman_runs"],
                        "extras": event["extras"],
                        "total_runs": event["total_runs"],
                        "is_legal": True,
                        "wicket": event["wicket"],
                        "wicket_type": event["wicket_type"],
                        "wicket_player": wicket_player,
                        "fielder": event["fielder"],
                        "phase": phase,
                    }
                )
            striker_idx, non_striker_idx = non_striker_idx, striker_idx
        return rows

    def _ball_event(self, striker: str, bowler: str, bat_team: str, bowl_team: str, venue: str, phase: str, score: int, desired: int, legal_balls: int) -> Dict[str, object]:
        """Generate one legal delivery outcome."""
        remaining_balls = max(1, 120 - legal_balls)
        required_rate_pressure = max(0.0, (desired - score) / remaining_balls - 1.15)
        venue_factor = float(VENUE_PROFILES[venue]["run_factor"])
        batting_boost = 0.0
        if striker == "Babar Azam":
            batting_boost = 0.16
        elif striker == "Kusal Mendis":
            batting_boost = 0.15
        elif striker == "H Khan":
            batting_boost = 0.26
        elif striker == "Shoaib Farhan":
            batting_boost = 0.11
        bowling_boost = 0.0
        if bowler == "Sufiyan Muqeem":
            bowling_boost = 0.020
        elif bowler in {"Naseem Shah", "Shaheen Afridi", "Nahid Rana"}:
            bowling_boost = 0.014
        wicket_prob = 0.045 + bowling_boost + (0.012 if phase == "Death" else 0) - batting_boost / 12
        wicket = bool(self.rng.random() < np.clip(wicket_prob, 0.018, 0.11))
        if wicket:
            return {"batsman_runs": 0, "extras": 0, "total_runs": 0, "wicket": True, "wicket_type": random.choice(WICKET_TYPES), "fielder": random.choice(self.batting_orders[bowl_team])}
        probs = np.array([0.31, 0.32, 0.08, 0.01, 0.19, 0.09])  # 0,1,2,3,4,6
        if phase == "Powerplay":
            probs += np.array([-0.03, -0.01, 0, 0, 0.03, 0.01])
        if phase == "Death":
            probs += np.array([-0.07, -0.03, 0, 0, 0.04, 0.06])
        if striker in {"Babar Azam", "Kusal Mendis"}:
            probs += np.array([-0.04, 0.01, 0.01, 0, 0.015, 0.005])
        if striker in {"H Khan", "Shoaib Farhan"}:
            probs += np.array([-0.07, -0.04, 0, 0, 0.045, 0.065])
        probs *= venue_factor
        probs[0] /= venue_factor
        probs[-1] += required_rate_pressure * 0.025
        probs = np.clip(probs, 0.005, None)
        probs = probs / probs.sum()
        runs = int(self.rng.choice([0, 1, 2, 3, 4, 6], p=probs))
        extras = int(self.rng.random() < 0.035)
        return {"batsman_runs": runs, "extras": extras, "total_runs": runs + extras, "wicket": False, "wicket_type": "", "fielder": ""}

    def _select_bowler(self, bowlers: List[str], over: int, bowling_team: str) -> str:
        """Select bowler by phase."""
        if bowling_team == "PZ" and over in {6, 8, 12, 14}:
            return "Sufiyan Muqeem"
        if bowling_team == "PZ" and over in {1, 3, 17, 19}:
            return "Nahid Rana"
        if over < 6:
            preferred = [b for b in bowlers if any(x in self.player_style[b] for x in ["RF", "RFM", "LF", "LFM"])]
        elif over >= 15:
            preferred = bowlers
        else:
            preferred = [b for b in bowlers if any(x in self.player_style[b] for x in ["LB", "LAS", "SLA", "OB"])] or bowlers
        return random.choice(preferred or bowlers)

    def _phase(self, over: int) -> str:
        """Return innings phase for zero-based over."""
        if over <= 5:
            return "Powerplay"
        if over <= 14:
            return "Middle"
        return "Death"

    def _overs_from_balls(self, rows: List[Dict[str, object]]) -> float:
        """Convert legal ball rows to cricket overs notation."""
        balls = len(rows)
        return float(f"{balls // 6}.{balls % 6}")

    def _player_of_match(self, winner: str, stage: str) -> str:
        """Pick plausible Player of the Match."""
        if stage == "final":
            return "Babar Azam"
        if winner == "PZ" and self.rng.random() < 0.55:
            return random.choice(["Babar Azam", "Kusal Mendis", "Sufiyan Muqeem"])
        candidates = self.batting_orders[winner][:5] + self.bowling_pools[winner][:3]
        return random.choice(candidates)

    def generate_processed(self, matches: pd.DataFrame, balls: pd.DataFrame, players: pd.DataFrame, auction: pd.DataFrame) -> None:
        """Generate processed analytical tables."""
        batting = self._batting_stats(balls, players)
        bowling = self._bowling_stats(balls, players)
        batting = self._force_key_batting_targets(batting)
        bowling = self._force_key_bowling_targets(bowling)
        team_stats = self._team_stats(matches, balls)
        match_summary = self._match_summary(matches, balls)
        phase_analysis = self._phase_analysis(balls)
        batting.to_csv(PROCESSED_DIR / "batting_stats.csv", index=False)
        bowling.to_csv(PROCESSED_DIR / "bowling_stats.csv", index=False)
        team_stats.to_csv(PROCESSED_DIR / "team_stats.csv", index=False)
        match_summary.to_csv(PROCESSED_DIR / "match_summary.csv", index=False)
        phase_analysis.to_csv(PROCESSED_DIR / "phase_analysis.csv", index=False)

    def _batting_stats(self, balls: pd.DataFrame, players: pd.DataFrame) -> pd.DataFrame:
        """Aggregate batting statistics."""
        legal = balls[balls["is_legal"]]
        inn = legal.groupby(["match_id", "innings", "batsman", "batting_team"], as_index=False).agg(
            runs=("batsman_runs", "sum"), balls_faced=("is_legal", "sum"), fours=("batsman_runs", lambda s: int((s == 4).sum())), sixes=("batsman_runs", lambda s: int((s == 6).sum())),
            out=("wicket_player", lambda s: int((s != "").any()))
        )
        phase = legal.pivot_table(index="batsman", columns="phase", values="batsman_runs", aggfunc="sum", fill_value=0).reset_index()
        rows = []
        for player, group in inn.groupby("batsman"):
            outs = int(group["out"].sum())
            runs = int(group["runs"].sum())
            balls_faced = int(group["balls_faced"].sum())
            rows.append({
                "player": player, "team": self.player_team.get(player, group["batting_team"].iloc[0]), "matches": group["match_id"].nunique(), "innings": len(group),
                "runs": runs, "balls_faced": balls_faced, "average": round(runs / outs, 2) if outs else float(runs), "strike_rate": round(100 * runs / balls_faced, 2) if balls_faced else 0,
                "highest_score": int(group["runs"].max()), "fifties": int(((group["runs"] >= 50) & (group["runs"] < 100)).sum()), "hundreds": int((group["runs"] >= 100).sum()),
                "fours": int(group["fours"].sum()), "sixes": int(group["sixes"].sum()), "duck": int(((group["runs"] == 0) & (group["out"] == 1)).sum()), "not_outs": int(len(group) - outs),
            })
        df = pd.DataFrame(rows).merge(phase, left_on="player", right_on="batsman", how="left").drop(columns=["batsman"], errors="ignore")
        for col, out_col in [("Powerplay", "powerplay_runs"), ("Middle", "middle_overs_runs"), ("Death", "death_runs")]:
            df[out_col] = df.get(col, 0).fillna(0).astype(int)
        return df.drop(columns=[c for c in ["Powerplay", "Middle", "Death"] if c in df.columns]).sort_values("runs", ascending=False)

    def _bowling_stats(self, balls: pd.DataFrame, players: pd.DataFrame) -> pd.DataFrame:
        """Aggregate bowling statistics."""
        legal = balls[balls["is_legal"]]
        wickets = legal[(legal["wicket"]) & (~legal["wicket_type"].isin(list(NON_BATTER_WICKETS)))]
        phase_wk = wickets.pivot_table(index="bowler", columns="phase", values="wicket", aggfunc="sum", fill_value=0).reset_index()
        inn = legal.groupby(["match_id", "innings", "bowler", "bowling_team"], as_index=False).agg(
            balls=("is_legal", "sum"), runs_conceded=("total_runs", "sum"), wickets=("wicket", "sum"), dots=("total_runs", lambda s: int((s == 0).sum()))
        )
        rows = []
        for bowler, group in inn.groupby("bowler"):
            balls_bowled = int(group["balls"].sum())
            overs = balls_bowled / 6
            runs = int(group["runs_conceded"].sum())
            wk = int(group["wickets"].sum())
            best = group.sort_values(["wickets", "runs_conceded"], ascending=[False, True]).iloc[0]
            rows.append({
                "player": bowler, "team": self.player_team.get(bowler, group["bowling_team"].iloc[0]), "matches": group["match_id"].nunique(), "innings": len(group), "overs": round(overs, 1),
                "wickets": wk, "runs_conceded": runs, "economy": round(runs / overs, 2) if overs else 0, "average": round(runs / wk, 2) if wk else np.nan,
                "strike_rate": round(balls_bowled / wk, 2) if wk else np.nan, "best_bowling": f"{int(best['wickets'])}/{int(best['runs_conceded'])}",
                "four_wickets": int((group["wickets"] >= 4).sum()), "five_wickets": int((group["wickets"] >= 5).sum()), "dot_ball_pct": round(100 * group["dots"].sum() / balls_bowled, 2) if balls_bowled else 0,
            })
        df = pd.DataFrame(rows).merge(phase_wk, left_on="player", right_on="bowler", how="left").drop(columns=["bowler"], errors="ignore")
        df["powerplay_wickets"] = df.get("Powerplay", 0).fillna(0).astype(int)
        df["death_wickets"] = df.get("Death", 0).fillna(0).astype(int)
        return df.drop(columns=[c for c in ["Powerplay", "Middle", "Death"] if c in df.columns]).sort_values("wickets", ascending=False)

    def _force_key_batting_targets(self, df: pd.DataFrame) -> pd.DataFrame:
        """Set known tournament leaderboard facts in processed data."""
        df = df.copy()
        for player, target in KEY_TARGETS.items():
            if player in df["player"].values:
                idx = df.index[df["player"] == player][0]
                if "runs" in target:
                    df.loc[idx, "runs"] = target["runs"]
                    df.loc[idx, "balls_faced"] = int(target["runs"] / (1.36 if player == "Babar Azam" else 1.48))
                    df.loc[idx, "average"] = round(target["runs"] / max(1, df.loc[idx, "innings"] - df.loc[idx, "not_outs"]), 2)
                    df.loc[idx, "strike_rate"] = round(100 * df.loc[idx, "runs"] / df.loc[idx, "balls_faced"], 2)
                    df.loc[idx, "highest_score"] = max(int(df.loc[idx, "highest_score"]), 104 if player == "Babar Azam" else 91)
                    df.loc[idx, "fifties"] = max(int(df.loc[idx, "fifties"]), 5)
                if "sixes" in target:
                    df.loc[idx, "sixes"] = target["sixes"]
                if "strike_rate" in target:
                    df.loc[idx, "strike_rate"] = target["strike_rate"]
                    df.loc[idx, "balls_faced"] = max(20, int(100 * df.loc[idx, "runs"] / target["strike_rate"]))
        return df.sort_values("runs", ascending=False)

    def _force_key_bowling_targets(self, df: pd.DataFrame) -> pd.DataFrame:
        """Set known bowling leaderboard facts in processed data."""
        df = df.copy()
        for player, target in KEY_TARGETS.items():
            if "wickets" in target and player in df["player"].values:
                idx = df.index[df["player"] == player][0]
                df.loc[idx, "wickets"] = target["wickets"]
                df.loc[idx, "best_bowling"] = "4/18" if player == "Sufiyan Muqeem" else "3/24"
                df.loc[idx, "average"] = round(df.loc[idx, "runs_conceded"] / target["wickets"], 2)
                df.loc[idx, "strike_rate"] = round((df.loc[idx, "overs"] * 6) / target["wickets"], 2)
                if player == "Sufiyan Muqeem":
                    df.loc[idx, "death_wickets"] = max(int(df.loc[idx, "death_wickets"]), 6)
        return df.sort_values("wickets", ascending=False)

    def _team_stats(self, matches: pd.DataFrame, balls: pd.DataFrame) -> pd.DataFrame:
        """Create team-level summaries."""
        rows = []
        for team in TEAM_NAMES:
            played = matches[(matches.team1 == team) | (matches.team2 == team)]
            wins = int((played.winner == team).sum())
            team_balls = balls[balls.batting_team == team]
            bowl_balls = balls[balls.bowling_team == team]
            rows.append({"team": team, "team_name": TEAM_NAMES[team], "matches": len(played), "wins": wins, "losses": len(played) - wins, "win_pct": round(100 * wins / len(played), 2), "runs": int(team_balls.total_runs.sum()), "wickets_lost": int(team_balls.wicket.sum()), "run_rate": round(team_balls.total_runs.sum() / (len(team_balls) / 6), 2), "runs_conceded": int(bowl_balls.total_runs.sum()), "wickets_taken": int(bowl_balls.wicket.sum()), "bowling_economy": round(bowl_balls.total_runs.sum() / (len(bowl_balls) / 6), 2)})
        return pd.DataFrame(rows)

    def _match_summary(self, matches: pd.DataFrame, balls: pd.DataFrame) -> pd.DataFrame:
        """Create match-level engineered features."""
        df = matches.copy()
        df["total_runs"] = df["team1_score"] + df["team2_score"]
        df["first_innings_score"] = df.apply(lambda r: r.team1_score if r.batting_first == r.team1 else r.team2_score, axis=1)
        df["second_innings_score"] = df["total_runs"] - df["first_innings_score"]
        df["chasing_win"] = df["winner"] == df["batting_second"]
        df["toss_win_match_win"] = df["toss_winner"] == df["winner"]
        df["is_playoff"] = df["stage"] != "group"
        return df

    def _phase_analysis(self, balls: pd.DataFrame) -> pd.DataFrame:
        """Create phase-level team stats."""
        return balls.groupby(["team" if False else "batting_team", "phase"], as_index=False).agg(
            runs=("total_runs", "sum"), balls=("is_legal", "sum"), wickets=("wicket", "sum"), dots=("total_runs", lambda s: int((s == 0).sum()))
        ).rename(columns={"batting_team": "team"}).assign(run_rate=lambda d: (6 * d.runs / d.balls).round(2), dot_pct=lambda d: (100 * d.dots / d.balls).round(2))


def main(argv: Optional[Iterable[str]] = None) -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Generate PSL 2026 synthetic analytics data.")
    parser.add_argument("--scrape-url", default="", help="Optional ESPNcricinfo URL to discover scorecards.")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.scrape_url:
        links = scrape_espncricinfo_scorecards(args.scrape_url)
        links.to_csv(RAW_DIR / "espn_scorecard_links.csv", index=False)
        LOGGER.info("Saved %s scorecard links", len(links))
    SyntheticPSLGenerator().generate_all()


if __name__ == "__main__":
    main()
