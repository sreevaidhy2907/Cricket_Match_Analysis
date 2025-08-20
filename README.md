# Cricket_Match_Analysis with Power BI & SQLite

This project analyzes cricket match data using *Python, SQLite, and Power BI*.  
The pipeline extracts, transforms, and loads (ETL) ball-by-ball data into a database (cricsheet.db), runs SQL queries to generate insights, and exports results as CSVs for visualization in Power BI dashboards.

---

## 📂 Project Structure

Cricket_Match_analysis/
│
├── README.md               # Project overview (description, setup, usage, etc.)
├── .gitignore              # Ignore DB, results, temp files, etc.
├── requirements.txt        # Python dependencies (optional but recommended)
│
├── etl_cricsheet.py        # ETL script (builds cricsheet.db from JSON files)
├── analysis_cricsheet.py   # Runs SQL queries → exports CSVs
├── eda_cricsheet.py        # Generates 10 EDA visualizations (matplotlib, seaborn, plotly)
├── scrape_cricsheet.py     # Script to download latest JSON files from Cricsheet.org
│
├── /data                   # Input data
│   └── /json/              # JSON files (raw cricsheet data, ignored in GitHub)
│
├── /
---

## ⚙️ Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/sreevaidhy2907/Cricket_Match_Analysis.git
   cd Cricket_Match_Analysis

2. Create a virtual environment and install dependencies:

python -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate      # Windows

pip install -r requirements.txt


3. Ensure you have cricsheet.db (SQLite database) in the project root.




---

▶️ Running the Analysis

Run the Python script to generate CSVs:

python analysis_cricsheet.py

This will create CSV files in the results/ folder, such as:

01_top20_batsmen_runs_per_format.csv

02_top20_bowlers_wickets_per_format.csv

03_test_teams_win_percentage.csv

…and more up to 20+ queries.



---

📊 Visualization in Power BI

1. Open Power BI Desktop.


2. Load data from results/ CSVs.


3. Use the prebuilt queries to create dashboards:

Batting Performance Dashboard

Bowling Performance Dashboard

Team Outcomes Dashboard



4. Add slicers for match type, player, team to make it interactive.




---

🚀 Features

Top batsmen & bowlers across formats.

Centuries, strike rates, highest scores.

Win/loss percentage analysis by team.

Bowling economy, strike rate, and extras conceded.

Partnership analysis and match outcomes.

Interactive dashboards in Power BI.



---

📌 Next Steps

Extend queries for time-series trend analysis.

Automate Power BI refresh from database.

Add predictive analytics (e.g., player performance forecast).



---

📝 License

MIT License.
Feel free to use and adapt!

---