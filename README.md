````md
# 🏏 PSL 2026 (HBL PSL 11) — Cricket Analytics Dashboard

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/Framework-Streamlit-red)
![Plotly](https://img.shields.io/badge/Visualization-Plotly-blueviolet)
![Pandas](https://img.shields.io/badge/Data-Pandas-yellow)
![License](https://img.shields.io/badge/License-MIT-green)

A **production-grade cricket analytics dashboard** built for **HBL PSL 11 (2026)** using **Python, Streamlit, Plotly, and Pandas**. This project provides end-to-end tournament analytics through a deterministic synthetic scorebook generator, advanced data processing pipelines, and an interactive multi-page analytics dashboard.

Designed as a **portfolio-ready sports analytics project**, it demonstrates **data engineering, exploratory analysis, statistical modeling, KPI design, and interactive dashboard development**.

---

## 📌 Project Overview

The **Pakistan Super League 2026 (PSL 11)** season ran from **26 March to 3 May 2026**, featuring an **expanded 8-team format** and the introduction of the **inaugural player auction system**.

### 🏆 Season Highlights
- **Champions:** Peshawar Zalmi  
- **Runner-Up:** Hyderabad Kingsmen *(debut season)*  
- **Final Result:** Peshawar Zalmi won by **5 wickets**

The dashboard transforms tournament data into actionable insights across **teams, players, venues, auctions, and match strategies**.

---

# 📊 Dashboard Modules

The dashboard consists of **7 specialized analytical sections**, each focused on a key dimension of PSL performance analysis.

## 1️⃣ Tournament Overview
Provides high-level tournament KPIs and season summaries.

### Features
- Tournament KPI cards
- Champion and runner-up summary
- Venue distribution analysis
- Match calendar heatmap
- Tournament-wide performance metrics

---

## 2️⃣ Team Analysis
Evaluates team performance patterns and comparative strengths.

### Features
- Dynamic points table
- Head-to-head matchup heatmaps
- Team consistency metrics
- Team of the Tournament logic
- Radar chart performance profiling

### Team Radar Metrics
- Batting Strength
- Bowling Depth
- Death Overs Efficiency
- Consistency Index
- Match Finishing Ability

---

## 3️⃣ Batting Analysis
Advanced player batting insights across match phases.

### Features
- Batting Average vs Strike Rate analysis
- Boundary contribution metrics
- Consistency scoring
- Phase-wise performance breakdown:
  - Powerplay Overs
  - Middle Overs
  - Death Overs

### Key Metric: Impact Score
A weighted metric to evaluate batting effectiveness:

```math
(Runs × Strike Rate / 100)
+ Boundary Bonus
+ Milestone Bonus
````

---

## 4️⃣ Bowling Analysis

Comprehensive bowling performance evaluation.

### Features

* Wicket leaderboards
* Economy vs Strike Rate scatter plots
* Death-over bowling analytics
* Dot-ball efficiency tracking

### Key Metric: Death Specialist Score

Measures bowling effectiveness during **overs 16–20** using:

* Dot-ball percentage
* Wicket-taking frequency
* Economy under pressure

---

## 5️⃣ Match Insights

Analyzes game flow and winning patterns.

### Features

* Playoff progression Sankey diagrams
* Win-margin distribution
* Toss impact analysis
* Chasing vs defending success rates

---

## 6️⃣ Venue Analysis

Examines venue-specific match behavior.

### Features

* Pitch behavior modeling
* Run distribution box plots
* Venue scoring trends
* Home-ground advantage insights

---

## 7️⃣ Auction Value Analytics

Measures player value and auction efficiency.

### Features

* Performance-per-rupee analysis
* Category ROI evaluation
* Budget-to-win correlation
* Auction tier effectiveness

### Player Categories

* Platinum
* Diamond
* Gold
* Silver
* Emerging

---

# 🧠 Analytics Methodology

## Batting Metrics

### Impact Score

A custom weighted metric used to evaluate batting impact:

```python
Impact Score =
(Runs × Strike Rate / 100)
+ Boundary Bonus
+ Milestone Bonus
```

### Consistency Index

Measures player reliability:

```python
(30+ score innings / total innings) × 100
```

---

## Bowling Metrics

### Death Specialist Score

Calculated using:

* Dot-ball percentage
* Wickets in overs 16–20
* Economy rate under pressure

---

## Team Metrics

### Net Run Rate (NRR)

```python
(Total Runs Scored / Total Overs Faced)
-
(Total Runs Conceded / Total Overs Bowled)
```

---

# 🗂️ Project Structure

```text
psl-2026-analysis/
│
├── images/                  # Dashboard screenshots
│
├── data/
│   ├── raw/                 # Raw datasets
│   ├── processed/           # Cleaned datasets
│   └── fetch_data.py        # Synthetic data generator
│
├── notebooks/               # Exploratory Data Analysis
│
├── analysis/                # Core analytics modules
│   ├── batting.py
│   ├── bowling.py
│   └── team.py
│
├── dashboard/
│   └── app.py               # Streamlit app entry point
│
├── tests/                   # Metric validation tests
│
├── requirements.txt         # Dependencies
│
└── README.md
```

---

# 🚀 Installation & Setup

## 1. Clone Repository

```bash
git clone https://github.com/your-username/psl-2026-analysis.git

cd psl-2026-analysis
```

---

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 3. Run Dashboard

```bash
streamlit run dashboard/app.py
```

---

# 📈 Key Findings — PSL 2026

### 🏆 Champion Strategy

**Peshawar Zalmi's title-winning campaign** showed a **0.88 correlation between middle-over wicket preservation and match wins**.

### 🏟️ Venue Bias

**Lahore** emerged as the highest-scoring venue with an average first-innings score of **214 runs**.

### 💰 Auction ROI

**Emerging-category players** delivered approximately **3.5× greater value-per-rupee** than Platinum signings.

### 🎯 Toss Impact

Teams **chasing targets won 52.3% of matches**, indicating a slightly chase-friendly environment.

---

# 📷 Dashboard Preview

```md
# 📷 Dashboard Preview

## Tournament Overview
![Tournament Overview](images/1.png)

## Timeline & Distributions
![Timeline & Distributions](images/2.png)

## Team Performance Radar
![Team Performance Radar](images/3.png)

## Venue & Box Plot Analysis
![Venue & Box Plot Analysis](images/4.png)

## Player Impact Analysis
![Player Impact Analysis](images/5.png)

## Auction Value Metrics
![Auction Value Metrics](images/6.png)

## Match Insights
![Match Insights](images/7.png)

## Bowling Leaderboards
![Bowling Leaderboards](images/8.png)

## Final Match Breakdown
![Final Match Breakdown](images/9.png)
```


# 🛠️ Tech Stack

* **Python**
* **Pandas**
* **NumPy**
* **Plotly**
* **Streamlit**
* **Scikit-Learn**
* **Jupyter Notebook**

---

# 🎯 Project Goals

This project demonstrates:

✅ Data Analytics
✅ Sports Analytics
✅ Dashboard Engineering
✅ Data Visualization
✅ Statistical KPI Design
✅ Data Engineering Pipelines
✅ Production-grade Streamlit Apps

---

# 🤝 Contributing

Contributions are welcome.

Ideas for improvement include:

* Win probability modeling
* Player clustering/archetype analysis
* Match simulation engine
* Advanced predictive analytics

Feel free to **open an issue** or submit a **pull request**.

---

# 👨‍💻 Author

**Fayaz Khan**
*Data Analytics | Data Engineering | Sports Analytics*

---

## ⭐ Support

If you found this project useful, consider giving it a **star ⭐** on GitHub.

```
```
