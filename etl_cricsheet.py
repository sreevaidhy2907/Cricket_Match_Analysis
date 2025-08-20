import os
import json
import sqlite3
import glob

DB_FILE = "cricsheet.db"
DATA_FOLDER = "data/json"

def create_database():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
        print(f"[DB] Removed old database: {DB_FILE}")

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE matches (
            match_id TEXT PRIMARY KEY,
            team1 TEXT,
            team2 TEXT,
            match_type TEXT,
            venue TEXT,
            date TEXT,
            winner TEXT,
            victory_margin_runs INTEGER,
            victory_margin_wickets INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE deliveries (
            match_id TEXT,
            inning_number INTEGER,
            over INTEGER,
            ball INTEGER,
            batsman TEXT,
            bowler TEXT,
            non_striker TEXT,
            runs_batsman INTEGER,
            runs_extras INTEGER,
            runs_total INTEGER,
            wicket_kind TEXT,
            player_out TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Database and tables created successfully.")

def extract_outcome(info):
    """Extract winner and victory margins from the 'info' section."""
    winner = None
    victory_margin_runs = None
    victory_margin_wickets = None

    outcome = info.get("outcome", {})
    if isinstance(outcome, dict):
        winner = outcome.get("winner")

        # If victory was by runs
        if "by" in outcome and isinstance(outcome["by"], dict):
            if "runs" in outcome["by"]:
                victory_margin_runs = outcome["by"]["runs"]
            if "wickets" in outcome["by"]:
                victory_margin_wickets = outcome["by"]["wickets"]

    return winner, victory_margin_runs, victory_margin_wickets

def insert_data():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    json_files = glob.glob(os.path.join(DATA_FOLDER, "*.json"))
    print(f"[ETL] Found {len(json_files)} JSON files to process.")

    for file_path in json_files:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        info = data.get("info", {})
        match_id = str(info.get("match_id", os.path.basename(file_path).replace(".json", "")))
        teams = info.get("teams", ["", ""])
        team1 = teams[0] if len(teams) > 0 else ""
        team2 = teams[1] if len(teams) > 1 else ""
        match_type = info.get("match_type", "")
        venue = info.get("venue", "")
        date = None
        if "dates" in info and isinstance(info["dates"], list) and info["dates"]:
            date = info["dates"][0]

        winner, margin_runs, margin_wickets = extract_outcome(info)

        cur.execute("""
            INSERT OR IGNORE INTO matches (
                match_id, team1, team2, match_type, venue, date,
                winner, victory_margin_runs, victory_margin_wickets
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (match_id, team1, team2, match_type, venue, date,
              winner, margin_runs, margin_wickets))

        # Process innings
        innings = data.get("innings", [])
        for inning_number, inning_data in enumerate(innings, start=1):
            if not isinstance(inning_data, dict):
                continue

            overs = inning_data.get("overs", [])
            for over_data in overs:
                over_num = over_data.get("over")
                deliveries_list = over_data.get("deliveries", [])

                for ball_number, delivery in enumerate(deliveries_list, start=1):
                    batsman = delivery.get("batter", "")
                    bowler = delivery.get("bowler", "")
                    non_striker = delivery.get("non_striker", "")
                    runs_batsman = delivery.get("runs", {}).get("batter", 0)
                    runs_extras = delivery.get("runs", {}).get("extras", 0)
                    runs_total = delivery.get("runs", {}).get("total", 0)

                    wicket_kind = None
                    player_out = None
                    if "wickets" in delivery and delivery["wickets"]:
                        wicket_info = delivery["wickets"][0]
                        wicket_kind = wicket_info.get("kind")
                        player_out = wicket_info.get("player_out")

                    cur.execute("""
                        INSERT INTO deliveries (
                            match_id, inning_number, over, ball, batsman, bowler, non_striker,
                            runs_batsman, runs_extras, runs_total, wicket_kind, player_out
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        match_id, inning_number, over_num, ball_number, batsman, bowler, non_striker,
                        runs_batsman, runs_extras, runs_total, wicket_kind, player_out
                    ))

    conn.commit()
    conn.close()
    print("[ETL] Data inserted successfully.")

def main():
    create_database()
    insert_data()

if __name__ == "__main__":
    main()