"""Streamlit dashboard for PSL 2026 complete tournament analysis."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Iterable, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from analysis.auction_value import budget_utilization, performance_score, value_for_money  # noqa: E402
from analysis.batting import consistency_index, impact_score, partnership_extractor  # noqa: E402
from analysis.bowling import death_specialist_rank, dot_ball_percentage, phase_bowling_stats, wicket_type_breakdown  # noqa: E402
from analysis.phases import over_progression, team_phase_summary  # noqa: E402
from analysis.team import compute_points_table, head_to_head_matrix, radar_metrics  # noqa: E402
from analysis.venue import chasing_stats, venue_pitch_type, venue_summary  # noqa: E402
from config import DATA_DIR, PROCESSED_DIR, RAW_DIR, TEAM_COLORS, TEAM_NAMES, TOURNAMENT_NAME, VENUE_PROFILES  # noqa: E402

LOGGER = logging.getLogger(__name__)
PAK_GREEN = "#01411C"
GOLD = "#FFD700"
WHITE = "#FFFFFF"
PAGE_TITLE = "PSL 2026 Analysis Dashboard"

st.set_page_config(page_title=PAGE_TITLE, page_icon="🏏", layout="wide", initial_sidebar_state="expanded")

CUSTOM_CSS = f"""
<style>
.main {{ background: linear-gradient(135deg, #06110B 0%, #0A1F13 45%, #08130D 100%); }}
.hero {{ padding: 1.4rem; border-radius: 22px; background: linear-gradient(120deg, {PAK_GREEN}, #0F6B35); border: 1px solid rgba(255,215,0,.35); margin-bottom: 1rem; }}
.hero h1 {{ color: white; font-size: 2.5rem; margin-bottom: .25rem; }}
.hero p {{ color: #E9F5EC; font-size: 1.05rem; }}
.kpi-card {{ padding: 1rem; border-radius: 18px; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.09); box-shadow: 0 8px 25px rgba(0,0,0,.22); }}
.kpi-card h3 {{ color: {GOLD}; font-size: .95rem; margin: 0; }}
.kpi-card p {{ color: white; font-size: 1.35rem; font-weight: 700; margin: .3rem 0 0 0; }}
.badge {{ color: {GOLD}; font-weight: 700; }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_data() -> dict[str, pd.DataFrame]:
    """Load all dashboard CSV datasets.

    Returns:
        Dictionary of named DataFrames.
    """
    files = {
        "matches": RAW_DIR / "matches.csv",
        "balls": RAW_DIR / "ball_by_ball.csv",
        "players": RAW_DIR / "players.csv",
        "squads": RAW_DIR / "squads.csv",
        "auction": RAW_DIR / "auction.csv",
        "batting": PROCESSED_DIR / "batting_stats.csv",
        "bowling": PROCESSED_DIR / "bowling_stats.csv",
        "team_stats": PROCESSED_DIR / "team_stats.csv",
        "phase": PROCESSED_DIR / "phase_analysis.csv",
        "match_summary": PROCESSED_DIR / "match_summary.csv",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing data files. Run `python data/fetch_data.py`. Missing: {missing}")
    data = {name: pd.read_csv(path) for name, path in files.items()}
    data["matches"]["date"] = pd.to_datetime(data["matches"]["date"])
    data["match_summary"]["date"] = pd.to_datetime(data["match_summary"]["date"])
    return data


def team_label(team: str) -> str:
    """Return display label for a team abbreviation."""
    return f"{team} — {TEAM_NAMES.get(team, team)}"


def kpi_card(title: str, value: str, delta: str | None = None) -> None:
    """Render custom KPI card."""
    delta_html = f"<small class='badge'>{delta}</small>" if delta else ""
    st.markdown(f"<div class='kpi-card'><h3>{title}</h3><p>{value}</p>{delta_html}</div>", unsafe_allow_html=True)


def download_table(df: pd.DataFrame, name: str) -> None:
    """Add a CSV download button below a table."""
    st.download_button(f"Download {name} CSV", df.to_csv(index=False).encode("utf-8"), file_name=f"{name}.csv", mime="text/csv")


def apply_global_filters(data: dict[str, pd.DataFrame], selected_team: str, selected_stage: str, selected_venue: str) -> dict[str, pd.DataFrame]:
    """Apply sidebar filters to match-level tables where useful."""
    filtered = {k: v.copy() for k, v in data.items()}
    matches = filtered["matches"]
    if selected_team != "All":
        matches = matches[(matches["team1"] == selected_team) | (matches["team2"] == selected_team)]
    if selected_stage != "All":
        matches = matches[matches["stage"] == selected_stage]
    if selected_venue != "All":
        matches = matches[matches["venue"] == selected_venue]
    filtered["matches_filtered"] = matches
    filtered["balls_filtered"] = filtered["balls"][filtered["balls"]["match_id"].isin(matches["match_id"])]
    return filtered


def color_sequence(teams: Iterable[str]) -> list[str]:
    """Return configured Plotly color sequence for teams."""
    return [TEAM_COLORS.get(team, GOLD) for team in teams]


def page_overview(data: dict[str, pd.DataFrame]) -> None:
    """Render tournament overview page."""
    matches = data["matches"]
    summary = data["match_summary"]
    st.markdown("<div class='hero'><h1>🏆 HBL PSL 11 — 2026</h1><p>Complete analytics dashboard for Pakistan Super League 2026: 8 teams, 44 matches, first auction era, and Peshawar Zalmi champions.</p></div>", unsafe_allow_html=True)
    cols = st.columns(4)
    with cols[0]:
        kpi_card("🏆 Champion", "Peshawar Zalmi", "2nd PSL title")
    with cols[1]:
        kpi_card("🥈 Runner-up", "Hyderabad Kingsmen", "Debut-season final")
    with cols[2]:
        kpi_card("🏏 Most Runs", "Babar Azam — 588", "+%.0f vs avg" % (588 - data["batting"]["runs"].mean()))
    with cols[3]:
        kpi_card("🎯 Most Wickets", "Sufiyan Muqeem — 22", "+%.0f vs avg" % (22 - data["bowling"]["wickets"].mean()))
    cols = st.columns(4)
    with cols[0]:
        kpi_card("💥 Most Sixes", "Shoaib Farhan — 23")
    with cols[1]:
        kpi_card("⚡ Best SR", "H Khan — 195.77")
    with cols[2]:
        kpi_card("🌟 Player of Series", "Sufiyan Muqeem")
    with cols[3]:
        kpi_card("🗓️ Season", "26 Mar – 3 May 2026")

    c1, c2 = st.columns(2)
    weekly = matches.assign(week=matches["date"].dt.to_period("W").astype(str)).groupby(["week", "stage"], as_index=False).size()
    with c1:
        fig = px.bar(weekly, x="week", y="size", color="stage", title="Tournament Timeline — Matches per Week", color_discrete_sequence=[PAK_GREEN, GOLD, "#6A0DAD", "#C8102E"])
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        venue_counts = matches["venue"].value_counts().reset_index()
        venue_counts.columns = ["venue", "matches"]
        fig = px.pie(venue_counts, values="matches", names="venue", hole=.45, title="Venue Distribution")
        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        toss = summary.groupby("toss_win_match_win", as_index=False).size()
        toss["label"] = toss["toss_win_match_win"].map({True: "Toss winner also won", False: "Toss winner lost"})
        fig = px.bar(toss, x="label", y="size", color="label", title="Toss Win → Match Win Correlation", color_discrete_sequence=[GOLD, PAK_GREEN])
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        calendar = matches.assign(day=matches["date"].dt.day, week=matches["date"].dt.isocalendar().week.astype(int))
        fig = px.density_heatmap(calendar, x="day", y="week", z="match_id", histfunc="count", title="Heatmap Calendar — Match Result Timeline", color_continuous_scale="Greens")
        st.plotly_chart(fig, use_container_width=True)
    st.info("New in PSL 2026: two expansion teams (Hyderabad Kingsmen and Rawalpindiz) plus the first-ever auction system replacing the draft.")


def page_team_analysis(data: dict[str, pd.DataFrame]) -> None:
    """Render team analysis page."""
    matches = data["matches"]
    balls = data["balls"]
    points = compute_points_table(matches)
    st.header("Team Analysis")
    st.dataframe(points, use_container_width=True)
    download_table(points, "points_table")

    c1, c2 = st.columns(2)
    with c1:
        radar = radar_metrics(data["batting"], data["bowling"])
        fig = go.Figure()
        for team in radar["team"].unique():
            team_df = radar[radar["team"] == team]
            fig.add_trace(go.Scatterpolar(r=team_df["score"], theta=team_df["metric"], fill="toself", name=team, line_color=TEAM_COLORS.get(team)))
        fig.update_layout(title="Radar Chart — Team Comparison", polar=dict(radialaxis=dict(visible=True, range=[0, 100])))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        h2h = head_to_head_matrix(matches)
        fig = px.imshow(h2h, text_auto=True, title="Head-to-Head Matrix Heatmap", color_continuous_scale="Greens")
        st.plotly_chart(fig, use_container_width=True)

    prog = over_progression(balls)
    fig = px.line(prog, x="over", y="avg_runs", color="team", title="Team Run Rate Progression by Over", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        biggest = matches.groupby("winner", as_index=False).agg(biggest_margin=("win_margin", "max"))
        fig = px.bar(biggest, y="winner", x="biggest_margin", orientation="h", color="winner", title="Biggest Wins by Team", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        toss_decisions = matches.groupby(["toss_winner", "toss_decision"], as_index=False).size()
        fig = px.bar(toss_decisions, x="toss_winner", y="size", color="toss_decision", barmode="group", title="Toss Decision Analysis by Team")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("New Teams Spotlight")
    new_team = data["team_stats"][data["team_stats"]["team"].isin(["HHK", "RWP"])]
    st.dataframe(new_team, use_container_width=True)
    download_table(new_team, "new_teams_spotlight")

    st.subheader("Team of the Tournament — Auto-selected XI")
    bat_top = data["batting"].nlargest(6, "runs")[["player", "team", "runs", "strike_rate"]]
    bowl_top = data["bowling"].nlargest(5, "wickets")[["player", "team", "wickets", "economy"]]
    xi = pd.concat([bat_top.assign(justification="Elite batting output"), bowl_top.assign(justification="Wicket-taking/bowling control")], ignore_index=True).head(11)
    st.dataframe(xi, use_container_width=True)
    download_table(xi, "team_of_tournament")


def page_batting(data: dict[str, pd.DataFrame]) -> None:
    """Render batting analysis page."""
    batting = data["batting"]
    balls = data["balls"]
    st.header("Batting Analysis")
    top = batting.nlargest(15, "runs")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.dataframe(top, use_container_width=True)
        download_table(top, "top_15_run_scorers")
    with c2:
        fig = px.bar(top.sort_values("runs"), y="player", x="runs", orientation="h", color="team", title="Top 15 Run Scorers", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)

    fig = px.scatter(batting, x="average", y="strike_rate", size="runs", color="team", hover_name="player", title="Batting Average vs Strike Rate", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        boundary = batting.nlargest(15, "sixes")[["player", "team", "fours", "sixes"]]
        fig = px.bar(boundary, x="player", y=["fours", "sixes"], title="Boundary Leaderboard")
        st.plotly_chart(fig, use_container_width=True)
        download_table(boundary, "boundary_leaderboard")
    with c2:
        impact = impact_score(batting).head(15)
        fig = px.bar(impact, x="impact_score", y="player", orientation="h", color="team", title="Impact Score — Runs × SR/100 + Bonuses", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)
        download_table(impact, "batting_impact_score")

    phase_cols = ["player", "team", "powerplay_runs", "middle_overs_runs", "death_runs"]
    phase = batting.nlargest(12, "runs")[phase_cols].melt(id_vars=["player", "team"], var_name="phase", value_name="runs")
    fig = px.bar(phase, x="player", y="runs", color="phase", barmode="group", title="Phase Breakdown — Top Batters")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        cons = consistency_index(balls).head(15)
        fig = px.bar(cons, x="consistency_index", y="player", orientation="h", color="team", title="Consistency Index — % innings above 30", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)
        download_table(cons, "consistency_index")
    with c2:
        ducks = batting.groupby("team", as_index=False).agg(ducks=("duck", "sum"))
        fig = px.bar(ducks, x="team", y="ducks", color="team", title="Duck Analysis by Team", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)

    partnerships = partnership_extractor(balls).head(10)
    st.subheader("Best Partnerships of the Tournament")
    st.dataframe(partnerships, use_container_width=True)
    download_table(partnerships, "best_partnerships")

    babar = balls[balls["batsman"] == "Babar Azam"].groupby("match_id", as_index=False).agg(runs=("batsman_runs", "sum"))
    fig = px.line(babar, x="match_id", y="runs", markers=True, title="Babar Azam's Journey — Match-by-Match Runs")
    st.plotly_chart(fig, use_container_width=True)

    prog = over_progression(balls)
    fig = px.area(prog, x="over", y="avg_runs", color="team", title="Area Chart — Innings Score Build-up by Over", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)


def page_bowling(data: dict[str, pd.DataFrame]) -> None:
    """Render bowling analysis page."""
    bowling = data["bowling"]
    balls = data["balls"]
    st.header("Bowling Analysis")
    top = bowling.nlargest(15, "wickets")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.dataframe(top, use_container_width=True)
        download_table(top, "top_15_wicket_takers")
    with c2:
        fig = px.bar(top.sort_values("wickets"), x="wickets", y="player", orientation="h", color="team", title="Top 15 Wicket Takers", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)

    fig = px.scatter(bowling, x="economy", y="strike_rate", size="wickets", color="team", hover_name="player", title="Economy Rate vs Strike Rate", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        death = death_specialist_rank(balls).head(15)
        fig = px.bar(death, x="death_score", y="player", orientation="h", color="team", title="Death Bowling Specialist Ranking", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)
        download_table(death, "death_bowling_rank")
    with c2:
        phase = phase_bowling_stats(balls)
        pp = phase[phase["phase"] == "Powerplay"].sort_values(["wickets", "economy"], ascending=[False, True]).head(15)
        fig = px.bar(pp, x="wickets", y="player", orientation="h", color="economy", title="Powerplay Bowling Ranking")
        st.plotly_chart(fig, use_container_width=True)
        download_table(pp, "powerplay_bowling_rank")

    c1, c2 = st.columns(2)
    with c1:
        wt = wicket_type_breakdown(balls)
        suf = wt[wt["player"] == "Sufiyan Muqeem"]
        fig = px.pie(suf if not suf.empty else wt.head(8), names="wicket_type", values="wickets", hole=.45, title="Donut — Wicket Type Breakdown")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        dots = dot_ball_percentage(balls).head(15)
        fig = px.bar(dots, x="dot_ball_pct", y="player", orientation="h", color="team", title="Dot Ball Percentage Leaderboard", color_discrete_map=TEAM_COLORS)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Sufiyan Muqeem Spotlight")
    suf_balls = balls[balls["bowler"] == "Sufiyan Muqeem"]
    over_impact = suf_balls.groupby("over", as_index=False).agg(runs=("total_runs", "sum"), wickets=("wicket", "sum"), balls=("is_legal", "sum"))
    over_impact["economy"] = 6 * over_impact["runs"] / over_impact["balls"].clip(lower=1)
    fig = go.Figure()
    fig.add_bar(x=over_impact["over"], y=over_impact["wickets"], name="Wickets", marker_color=GOLD)
    fig.add_scatter(x=over_impact["over"], y=over_impact["economy"], name="Economy", yaxis="y2")
    fig.update_layout(title="Sufiyan Muqeem — Over-by-Over Impact", yaxis2=dict(overlaying="y", side="right"))
    st.plotly_chart(fig, use_container_width=True)

    venue_bowl = balls.groupby(["venue", "bowler"], as_index=False).agg(runs=("total_runs", "sum"), balls=("is_legal", "sum"), wickets=("wicket", "sum"))
    venue_bowl["economy"] = 6 * venue_bowl["runs"] / venue_bowl["balls"].clip(lower=1)
    fig = px.box(venue_bowl, x="venue", y="economy", title="Bowling Economy Distribution by Venue")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Best Individual Spells")
    spell = balls.groupby(["match_id", "innings", "bowler", "bowling_team"], as_index=False).agg(runs=("total_runs", "sum"), wickets=("wicket", "sum"), balls=("is_legal", "sum"))
    spell["figures"] = spell["wickets"].astype(str) + "/" + spell["runs"].astype(str)
    best = spell.sort_values(["wickets", "runs"], ascending=[False, True]).head(15)
    st.dataframe(best, use_container_width=True)
    download_table(best, "best_spells")


def page_match_insights(data: dict[str, pd.DataFrame]) -> None:
    """Render match insights page."""
    matches = data["matches_filtered"]
    all_matches = data["matches"]
    balls = data["balls"]
    st.header("Match Insights")
    st.dataframe(matches, use_container_width=True)
    download_table(matches, "filtered_match_results")

    c1, c2 = st.columns(2)
    with c1:
        summary = data["match_summary"]
        fig = px.histogram(summary, x="first_innings_score", nbins=18, title="Histogram — First Innings Score Distribution")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        chase = summary["chasing_win"].value_counts(normalize=True).mul(100).reset_index()
        chase.columns = ["Chasing Win", "Win %"]
        fig = px.bar(chase, x="Chasing Win", y="Win %", title="Chasing vs Defending Win %")
        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        closest = all_matches.sort_values("win_margin").head(5)
        st.subheader("Closest Matches")
        st.dataframe(closest, use_container_width=True)
        download_table(closest, "closest_matches")
    with c2:
        biggest = all_matches.sort_values("win_margin", ascending=False).head(5)
        st.subheader("Biggest Victories")
        st.dataframe(biggest, use_container_width=True)
        download_table(biggest, "biggest_victories")

    st.subheader("Playoff Journey Flowchart")
    labels = ["Qualifier: PZ vs HHK", "PZ to Final", "HHK to Eliminator 2", "Eliminator 1: ISU vs QTG", "ISU", "Eliminator 2: HHK vs ISU", "HHK to Final", "Final: PZ vs HHK", "Champion: PZ"]
    fig = go.Figure(data=[go.Sankey(node=dict(label=labels, color=[GOLD, GOLD, "#6A0DAD", "#C8102E", "#C8102E", "#6A0DAD", "#6A0DAD", GOLD, GOLD]), link=dict(source=[0, 0, 3, 2, 5, 1, 6, 7], target=[1, 2, 4, 5, 6, 7, 7, 8], value=[1, 1, 1, 1, 1, 1, 1, 1]))])
    fig.update_layout(title="Sankey — PSL 2026 Playoff Bracket")
    st.plotly_chart(fig, use_container_width=True)

    final_balls = balls[balls["match_id"] == 44].groupby(["innings", "over"], as_index=False).agg(runs=("total_runs", "sum"))
    final_balls["cum_runs"] = final_balls.groupby("innings")["runs"].cumsum()
    fig = px.line(final_balls, x="over", y="cum_runs", color="innings", markers=True, title="Final Deep Dive — PZ Chase vs HHK (PZ won by 5 wickets)")
    st.plotly_chart(fig, use_container_width=True)

    wins_timeline = all_matches.sort_values("date").assign(win=1).groupby(["date", "winner"], as_index=False).agg(wins=("win", "sum"))
    wins_timeline["cumulative_wins"] = wins_timeline.groupby("winner")["wins"].cumsum()
    fig = px.line(wins_timeline, x="date", y="cumulative_wins", color="winner", title="Momentum Chart — Wins Timeline", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    st.info("Super Over tracker: no super overs generated in the PSL 2026 synthetic scorebook.")
    pom = all_matches.groupby("player_of_match", as_index=False).size().sort_values("size", ascending=False)
    st.subheader("Player of the Match Awards Distribution")
    st.dataframe(pom, use_container_width=True)
    download_table(pom, "player_of_match_awards")


def page_venue(data: dict[str, pd.DataFrame]) -> None:
    """Render venue analysis page."""
    matches = data["matches"]
    balls = data["balls"]
    st.header("Venue Analysis")
    cards = venue_summary(matches)
    st.dataframe(cards, use_container_width=True)
    download_table(cards, "venue_summary")

    c1, c2 = st.columns(2)
    with c1:
        pitch = venue_pitch_type(balls)
        fig = go.Figure()
        for _, row in pitch.iterrows():
            fig.add_trace(go.Scatterpolar(r=[row.get("Pace", 0), row.get("Spin", 0), row.get("avg_runs_per_ball", 0) * 100], theta=["Pace wickets", "Spin wickets", "Run value"], fill="toself", name=row["venue"]))
        fig.update_layout(title="Pitch Behavior Radar — Pace vs Spin vs Scoring")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(cards, x="venue", y="avg_total_runs", color="pitch_type", title="Venue Comparison — Avg Total Runs")
        st.plotly_chart(fig, use_container_width=True)

    innings_scores = []
    for row in matches.itertuples(index=False):
        innings_scores.append({"venue": row.venue, "score": row.team1_score, "team": row.team1})
        innings_scores.append({"venue": row.venue, "score": row.team2_score, "team": row.team2})
    score_df = pd.DataFrame(innings_scores)
    fig = px.box(score_df, x="venue", y="score", color="venue", title="Box Plot — Run Distributions by Venue")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        best_bat = score_df.sort_values("score", ascending=False).groupby("venue").head(3)
        st.subheader("Best Batting Team Performances by Venue")
        st.dataframe(best_bat, use_container_width=True)
        download_table(best_bat, "best_batting_by_venue")
    with c2:
        bowl_venue = balls.groupby(["venue", "bowler"], as_index=False).agg(wickets=("wicket", "sum"), runs=("total_runs", "sum"))
        best_bowl = bowl_venue.sort_values(["venue", "wickets", "runs"], ascending=[True, False, True]).groupby("venue").head(3)
        st.subheader("Best Bowling Performances by Venue")
        st.dataframe(best_bowl, use_container_width=True)
        download_table(best_bowl, "best_bowling_by_venue")

    home = matches.groupby(["venue", "winner"], as_index=False).size().sort_values(["venue", "size"], ascending=[True, False]).groupby("venue").head(1)
    fig = px.bar(home, x="venue", y="size", color="winner", title="Venue Win Advantage — Most Wins by Team", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)


def page_auction(data: dict[str, pd.DataFrame]) -> None:
    """Render auction value analysis page."""
    batting, bowling, auction, squads = data["batting"], data["bowling"], data["auction"], data["squads"]
    st.header("Auction Value Analysis")
    perf = performance_score(batting, bowling)
    value = value_for_money(perf, auction)
    st.subheader("Performance per Rupee")
    st.dataframe(value.head(25), use_container_width=True)
    download_table(value, "auction_value_rankings")

    c1, c2 = st.columns(2)
    with c1:
        best = value.head(10)
        fig = px.bar(best, x="value_score", y="player", color="category", orientation="h", title="Best Buys of the Auction")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        worst = value[value["auction_price_crore"] >= value["auction_price_crore"].quantile(.70)].sort_values("performance_score").head(10)
        fig = px.bar(worst, x="performance_score", y="player", color="category", orientation="h", title="Worst Buys — Expensive Underperformers")
        st.plotly_chart(fig, use_container_width=True)

    matches = data["matches"]
    potm = matches.merge(auction, left_on="player_of_match", right_on="player", how="left")
    cat_potm = potm.groupby("category", as_index=False).size().dropna()
    fig = px.pie(cat_potm, names="category", values="size", hole=.45, title="Auction Category Breakdown — POTM Awards")
    st.plotly_chart(fig, use_container_width=True)

    spend = auction.groupby("team", as_index=False).agg(spend_crore=("auction_price_crore", "sum"))
    wins = matches.groupby("winner", as_index=False).size().rename(columns={"winner": "team", "size": "wins"})
    spend_perf = spend.merge(wins, on="team", how="left").fillna(0)
    corr = spend_perf["spend_crore"].corr(spend_perf["wins"])
    fig = px.scatter(spend_perf, x="spend_crore", y="wins", text="team", size="wins", color="team", title=f"Team Spending vs Performance — correlation {corr:.2f}", color_discrete_map=TEAM_COLORS)
    st.plotly_chart(fig, use_container_width=True)

    budget = budget_utilization(squads, auction)
    fig = px.bar(budget, x="team", y="spend_crore", color="category", title="Stacked Bar — Team Spending by Category")
    st.plotly_chart(fig, use_container_width=True)
    download_table(budget, "budget_utilization")

    emerging = value[value["category"] == "Emerging"].sort_values("value_score", ascending=False)
    st.subheader("Emerging Player Value")
    st.dataframe(emerging, use_container_width=True)
    download_table(emerging, "emerging_player_value")

    nrr_waterfall = data["team_stats"].copy()
    nrr_waterfall["net_runs"] = nrr_waterfall["runs"] - nrr_waterfall["runs_conceded"]
    fig = go.Figure(go.Waterfall(name="NRR components", x=nrr_waterfall["team"], y=nrr_waterfall["net_runs"], measure=["relative"] * len(nrr_waterfall)))
    fig.update_layout(title="Waterfall Chart — Net Run Components by Team")
    st.plotly_chart(fig, use_container_width=True)

    pz_form = matches.sort_values("date").tail(8)
    pz_win_prob = 100 * (pz_form["winner"] == "PZ").mean()
    fig = go.Figure(go.Indicator(mode="gauge+number", value=pz_win_prob, title={"text": "Gauge — PZ Current Form Win Probability"}, gauge={"axis": {"range": [0, 100]}, "bar": {"color": GOLD}, "steps": [{"range": [0, 50], "color": "#4d1f1f"}, {"range": [50, 75], "color": "#675c19"}, {"range": [75, 100], "color": PAK_GREEN}]}))
    st.plotly_chart(fig, use_container_width=True)


def main() -> None:
    """Dashboard entry point."""
    with st.spinner("Loading PSL 2026 data..."):
        data = load_data()

    st.sidebar.title("🏏 PSL 2026 Filters")
    page = st.sidebar.radio("Dashboard Page", ["Tournament Overview", "Team Analysis", "Batting Analysis", "Bowling Analysis", "Match Insights", "Venue Analysis", "Auction Value Analysis"])
    selected_team = st.sidebar.selectbox("Team", ["All"] + list(TEAM_NAMES.keys()), format_func=lambda x: "All Teams" if x == "All" else team_label(x))
    player_options = ["All"] + sorted(data["players"]["player"].unique().tolist())
    st.sidebar.selectbox("Player", player_options)
    selected_stage = st.sidebar.selectbox("Stage", ["All"] + sorted(data["matches"]["stage"].unique().tolist()))
    selected_venue = st.sidebar.selectbox("Venue", ["All"] + sorted(data["matches"]["venue"].unique().tolist()))
    data = apply_global_filters(data, selected_team, selected_stage, selected_venue)

    st.sidebar.markdown("---")
    st.sidebar.caption(f"{TOURNAMENT_NAME} • Synthetic scorebook with real 2026 context")

    if page == "Tournament Overview":
        page_overview(data)
    elif page == "Team Analysis":
        page_team_analysis(data)
    elif page == "Batting Analysis":
        page_batting(data)
    elif page == "Bowling Analysis":
        page_bowling(data)
    elif page == "Match Insights":
        page_match_insights(data)
    elif page == "Venue Analysis":
        page_venue(data)
    else:
        page_auction(data)


if __name__ == "__main__":
    main()
