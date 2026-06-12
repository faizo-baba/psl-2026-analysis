"""Project-wide configuration for the PSL 2026 analytics dashboard."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
VISUALS_DIR = BASE_DIR / "visuals"

RANDOM_SEED = 2026
TOTAL_MATCHES = 44
START_DATE = "2026-03-26"
END_DATE = "2026-05-03"
TOURNAMENT_NAME = "HBL PSL 11"

TEAM_COLORS: Dict[str, str] = {
    "PZ": "#F7C948",
    "HHK": "#6A0DAD",
    "ISU": "#C8102E",
    "QTG": "#1A1A1A",
    "LHQ": "#00B4D8",
    "KRK": "#003087",
    "MS": "#800000",
    "RWP": "#87CEEB",
}

TEAM_NAMES: Dict[str, str] = {
    "PZ": "Peshawar Zalmi",
    "HHK": "Hyderabad Kingsmen",
    "ISU": "Islamabad United",
    "QTG": "Quetta Gladiators",
    "LHQ": "Lahore Qalandars",
    "KRK": "Karachi Kings",
    "MS": "Multan Sultans",
    "RWP": "Rawalpindiz",
}

GROUPS: Dict[str, List[str]] = {
    "Group A": ["PZ", "ISU", "LHQ", "RWP"],
    "Group B": ["HHK", "QTG", "KRK", "MS"],
}

VENUE_MATCH_COUNTS: Dict[str, int] = {
    "Lahore": 15,
    "Rawalpindi": 11,
    "Faisalabad": 7,
    "Karachi": 6,
    "Multan": 4,
    "Peshawar": 1,
}

VENUE_PROFILES: Dict[str, Dict[str, float | str]] = {
    "Lahore": {"run_factor": 1.09, "pace_factor": 0.95, "spin_factor": 1.00, "type": "Batting friendly"},
    "Rawalpindi": {"run_factor": 0.98, "pace_factor": 1.20, "spin_factor": 0.88, "type": "Pace friendly"},
    "Faisalabad": {"run_factor": 1.02, "pace_factor": 1.00, "spin_factor": 1.00, "type": "Balanced"},
    "Karachi": {"run_factor": 0.96, "pace_factor": 0.90, "spin_factor": 1.25, "type": "Spin friendly"},
    "Multan": {"run_factor": 1.12, "pace_factor": 1.00, "spin_factor": 0.94, "type": "High scoring"},
    "Peshawar": {"run_factor": 1.00, "pace_factor": 1.04, "spin_factor": 1.02, "type": "Balanced"},
}

AUCTION_TIERS: Dict[str, float] = {
    "Platinum": 4.2,
    "Gold": 2.2,
    "Silver": 1.1,
    "Bronze": 0.6,
    "Emerging": 0.6,
}
TEAM_PURSE_CRORE = 45.0
EXTENDED_PURSE_CRORE = 50.5

PHASES = {
    "Powerplay": (0, 5),
    "Middle": (6, 14),
    "Death": (15, 19),
}

PLAYERS = {
    "PZ": [
        ("Babar Azam", "Batter", "Pakistan", "RHB", "Captain"),
        ("Kusal Mendis", "WK-Batter", "Sri Lanka", "RHB", "Overseas"),
        ("Saim Ayub", "All-rounder", "Pakistan", "LHB", "Local"),
        ("Tom Kohler-Cadmore", "Batter", "England", "RHB", "Overseas"),
        ("Mohammad Haris", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Aamer Jamal", "All-rounder", "Pakistan", "RHB/RFM", "Local"),
        ("Sufiyan Muqeem", "Bowler", "Pakistan", "LHB/LAS", "Player of Series"),
        ("Nahid Rana", "Bowler", "Bangladesh", "RHB/RF", "Overseas"),
        ("Luke Wood", "Bowler", "England", "RHB/LFM", "Overseas"),
        ("Arif Yaqoob", "Bowler", "Pakistan", "RHB/LB", "Local"),
        ("Mehrab Ali", "Emerging", "Pakistan", "RHB/RM", "Emerging"),
    ],
    "HHK": [
        ("Marnus Labuschagne", "Batter", "Australia", "RHB", "Captain"),
        ("H Khan", "Batter", "Pakistan", "RHB", "Best SR"),
        ("Dawid Malan", "Batter", "England", "LHB", "Overseas"),
        ("Azam Khan", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Faheem Ashraf", "All-rounder", "Pakistan", "LHB/RFM", "Local"),
        ("Usama Mir", "Bowler", "Pakistan", "RHB/LB", "Local"),
        ("Blessing Muzarabani", "Bowler", "Zimbabwe", "RHB/RF", "Overseas"),
        ("Zaman Khan", "Bowler", "Pakistan", "RHB/RFM", "Local"),
        ("Qasim Akram", "All-rounder", "Pakistan", "RHB/OB", "Local"),
        ("Sajjad Ali", "Emerging", "Pakistan", "LHB/SLA", "Emerging"),
        ("Haider Ali", "Batter", "Pakistan", "RHB", "Local"),
    ],
    "ISU": [
        ("Shadab Khan", "All-rounder", "Pakistan", "RHB/LB", "Captain"),
        ("Colin Munro", "Batter", "New Zealand", "LHB", "Overseas"),
        ("Alex Hales", "Batter", "England", "RHB", "Overseas"),
        ("Agha Salman", "All-rounder", "Pakistan", "RHB/OB", "Local"),
        ("Imad Wasim", "All-rounder", "Pakistan", "LHB/SLA", "Local"),
        ("Azam Tariq", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Hunain Shah", "Bowler", "Pakistan", "RHB/RFM", "Local"),
        ("Tymal Mills", "Bowler", "England", "RHB/LF", "Overseas"),
        ("Naseer Malik", "Emerging", "Pakistan", "RHB/OB", "Emerging"),
        ("Rumman Raees", "Bowler", "Pakistan", "RHB/LFM", "Local"),
        ("Haider Hassan", "Batter", "Pakistan", "LHB", "Emerging"),
    ],
    "QTG": [
        ("Rilee Rossouw", "Batter", "South Africa", "LHB", "Captain"),
        ("Saud Shakeel", "Batter", "Pakistan", "LHB", "Local"),
        ("Jason Roy", "Batter", "England", "RHB", "Overseas"),
        ("Sarfaraz Ahmed", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Mohammad Amir", "Bowler", "Pakistan", "LHB/LFM", "Local"),
        ("Abrar Ahmed", "Bowler", "Pakistan", "RHB/LB", "Local"),
        ("Mohammad Wasim Jr", "Bowler", "Pakistan", "RHB/RFM", "Local"),
        ("Wanindu Hasaranga", "All-rounder", "Sri Lanka", "RHB/LB", "Overseas"),
        ("Akeal Hosein", "Bowler", "West Indies", "LHB/SLA", "Overseas"),
        ("Khawaja Nafay", "Batter", "Pakistan", "RHB", "Emerging"),
        ("Usman Tariq", "Bowler", "Pakistan", "RHB/OB", "Emerging"),
    ],
    "LHQ": [
        ("Shaheen Afridi", "Bowler", "Pakistan", "LHB/LF", "Captain"),
        ("Fakhar Zaman", "Batter", "Pakistan", "LHB", "Local"),
        ("Rassie van der Dussen", "Batter", "South Africa", "RHB", "Overseas"),
        ("Sikandar Raza", "All-rounder", "Zimbabwe", "RHB/OB", "Overseas"),
        ("Haris Rauf", "Bowler", "Pakistan", "RHB/RF", "Local"),
        ("Zaman Qureshi", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Abdullah Shafique", "Batter", "Pakistan", "RHB", "Local"),
        ("David Wiese", "All-rounder", "Namibia", "RHB/RFM", "Overseas"),
        ("Jahandad Khan", "All-rounder", "Pakistan", "LHB/LFM", "Emerging"),
        ("Tahir Baig", "Batter", "Pakistan", "RHB", "Emerging"),
        ("Rashid Khan", "Bowler", "Afghanistan", "RHB/LB", "Overseas"),
    ],
    "KRK": [
        ("Shan Masood", "Batter", "Pakistan", "LHB", "Captain"),
        ("James Vince", "Batter", "England", "RHB", "Overseas"),
        ("Tim Seifert", "WK-Batter", "New Zealand", "RHB", "Overseas"),
        ("Shoaib Malik", "All-rounder", "Pakistan", "RHB/OB", "Local"),
        ("Hasan Ali", "Bowler", "Pakistan", "RHB/RFM", "Local"),
        ("Mohammad Nawaz", "All-rounder", "Pakistan", "LHB/SLA", "Local"),
        ("Mir Hamza", "Bowler", "Pakistan", "LHB/LFM", "Local"),
        ("Anwar Ali", "All-rounder", "Pakistan", "RHB/RFM", "Local"),
        ("Irfan Khan", "Batter", "Pakistan", "RHB", "Emerging"),
        ("Arafat Minhas", "All-rounder", "Pakistan", "LHB/SLA", "Emerging"),
        ("Tabraiz Shamsi", "Bowler", "South Africa", "RHB/LAS", "Overseas"),
    ],
    "MS": [
        ("Mohammad Rizwan MS", "WK-Batter", "Pakistan", "RHB", "Senior"),
        ("Shoaib Farhan", "Batter", "Pakistan", "RHB", "Most Sixes"),
        ("Iftikhar Ahmed", "All-rounder", "Pakistan", "RHB/OB", "Local"),
        ("Usman Khan", "WK-Batter", "Pakistan", "RHB", "Local"),
        ("Chris Jordan", "Bowler", "England", "RHB/RFM", "Overseas"),
        ("David Willey", "All-rounder", "England", "LHB/LFM", "Overseas"),
        ("Usama Khan", "Emerging", "Pakistan", "RHB/LB", "Emerging"),
        ("Abbas Afridi", "Bowler", "Pakistan", "RHB/RFM", "Local"),
        ("Khushdil Shah", "All-rounder", "Pakistan", "LHB/SLA", "Local"),
        ("Reeza Hendricks", "Batter", "South Africa", "RHB", "Overseas"),
        ("Faisal Akram", "Bowler", "Pakistan", "LHB/LAS", "Emerging"),
    ],
    "RWP": [
        ("Mohammad Rizwan", "WK-Batter", "Pakistan", "RHB", "Captain"),
        ("Naseem Shah", "Bowler", "Pakistan", "RHB/RF", "Marquee"),
        ("Finn Allen", "Batter", "New Zealand", "RHB", "Overseas"),
        ("Kamran Ghulam", "Batter", "Pakistan", "RHB", "Local"),
        ("Mohammad Hafeez", "All-rounder", "Pakistan", "RHB/OB", "Local"),
        ("Mohammad Hasnain", "Bowler", "Pakistan", "RHB/RF", "Local"),
        ("Daniel Sams", "All-rounder", "Australia", "RHB/LFM", "Overseas"),
        ("Mehrab Khan", "Emerging", "Pakistan", "RHB/RM", "Emerging"),
        ("Aamir Khan", "Bowler", "Pakistan", "RHB/RFM", "Emerging"),
        ("Ben Duckett", "Batter", "England", "LHB", "Overseas"),
        ("Yasir Shah", "Bowler", "Pakistan", "RHB/LB", "Local"),
    ],
}

BATTER_ROLES = {"Batter", "WK-Batter", "All-rounder", "Emerging"}
BOWLER_ROLES = {"Bowler", "All-rounder", "Emerging"}
BOWLING_STYLE_TYPES = {
    "RF": "Pace", "RFM": "Pace", "RM": "Pace", "LF": "Pace", "LFM": "Pace",
    "LB": "Spin", "LAS": "Spin", "SLA": "Spin", "OB": "Spin",
}

KEY_TARGETS = {
    "Babar Azam": {"runs": 588},
    "Kusal Mendis": {"runs": 550},
    "Sufiyan Muqeem": {"wickets": 22},
    "Nahid Rana": {"wickets": 9},
    "Shoaib Farhan": {"sixes": 23},
    "H Khan": {"strike_rate": 195.77},
}

STAGES = ["group", "qualifier", "eliminator", "final"]
