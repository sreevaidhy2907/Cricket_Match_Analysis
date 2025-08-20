# analysis_cricsheet.py
# Produces 20 descriptive CSVs from cricsheet.db (built by your ETL).
# Each CSV is saved to results/ and includes match_type where applicable.

import os
import sqlite3
import pandas as pd

DB_FILE = "cricsheet.db"
OUT_DIR = "results"
os.makedirs(OUT_DIR, exist_ok=True)

def run_query(name, sql):
    path = os.path.join(OUT_DIR, name + ".csv")
    try:
        with sqlite3.connect(DB_FILE) as conn:
            df = pd.read_sql_query(sql, conn)
        df.to_csv(path, index=False)
    except Exception as e:
        pd.DataFrame({"error": [str(e)]}).to_csv(path, index=False)

queries = [
    # 1
    ("01_top20_batsmen_runs_per_format", """
        WITH per_batter AS (
            SELECT m.match_type, d.batsman, SUM(d.runs_batsman) AS total_runs
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            WHERE d.batsman <> ''
            GROUP BY m.match_type, d.batsman
        )
        SELECT *
        FROM (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY match_type ORDER BY total_runs DESC) AS rn
            FROM per_batter
        )
        WHERE rn <= 20
        ORDER BY match_type, total_runs DESC;
    """),
    # 2
    ("02_top20_bowlers_wickets_per_format", """
        WITH per_bowler AS (
            SELECT m.match_type, d.bowler,
                   SUM(CASE WHEN d.wicket_kind IS NOT NULL AND LOWER(d.wicket_kind) NOT LIKE 'run out%' THEN 1 ELSE 0 END) AS wickets
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            WHERE d.bowler <> ''
            GROUP BY m.match_type, d.bowler
        )
        SELECT *
        FROM (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY match_type ORDER BY wickets DESC) AS rn
            FROM per_bowler
        )
        WHERE rn <= 20
        ORDER BY match_type, wickets DESC;
    """),
    # 3
    ("03_test_teams_win_percentage", """
        WITH teams AS (
            SELECT team1 AS team FROM matches WHERE match_type='Test'
            UNION ALL
            SELECT team2 AS team FROM matches WHERE match_type='Test'
        ),
        played AS (
            SELECT team, COUNT(*) AS matches_played FROM teams GROUP BY team
        ),
        wins AS (
            SELECT winner AS team, COUNT(*) AS matches_won
            FROM matches
            WHERE match_type='Test' AND winner <> ''
            GROUP BY winner
        )
        SELECT p.team, p.matches_played, COALESCE(w.matches_won,0) AS matches_won,
               ROUND(COALESCE(w.matches_won,0) * 100.0 / p.matches_played, 2) AS win_percentage
        FROM played p
        LEFT JOIN wins w ON p.team=w.team
        ORDER BY win_percentage DESC
        LIMIT 20;
    """),
    # 4
    ("04_centuries_per_format", """
        WITH batter_innings AS (
            SELECT m.match_type, d.match_id, d.inning_number, d.batsman, SUM(d.runs_batsman) AS runs_innings
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            GROUP BY m.match_type, d.match_id, d.inning_number, d.batsman
        )
        SELECT match_type, COUNT(*) AS centuries
        FROM batter_innings
        WHERE runs_innings >= 100
        GROUP BY match_type;
    """),
    # 5
    ("05_narrowest_victory_by_runs", """
        SELECT match_id, match_type, venue, date, winner, victory_margin_runs
        FROM matches
        WHERE victory_margin_runs IS NOT NULL
        ORDER BY victory_margin_runs ASC
        LIMIT 20;
    """),
    # 6
    ("06_narrowest_victory_by_wickets", """
        SELECT match_id, match_type, venue, date, winner, victory_margin_wickets
        FROM matches
        WHERE victory_margin_wickets IS NOT NULL
        ORDER BY victory_margin_wickets ASC
        LIMIT 20;
    """),
    # 7
    ("07_highest_team_totals_per_format", """
        SELECT m.match_type, m.match_id, team, SUM(runs_total) AS total_runs
        FROM (
            SELECT match_id, inning_number, batsman AS team, runs_total
            FROM deliveries
        ) d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, m.match_id, team
        ORDER BY total_runs DESC
        LIMIT 20;
    """),
    # 8
    ("08_most_sixes_per_format", """
        SELECT m.match_type, d.batsman, COUNT(*) AS sixes
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE runs_batsman = 6
        GROUP BY m.match_type, d.batsman
        ORDER BY sixes DESC
        LIMIT 20;
    """),
    # 9
    ("09_most_fours_per_format", """
        SELECT m.match_type, d.batsman, COUNT(*) AS fours
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE runs_batsman = 4
        GROUP BY m.match_type, d.batsman
        ORDER BY fours DESC
        LIMIT 20;
    """),
    # 10
    ("10_bowlers_best_strike_rate", """
        SELECT m.match_type, d.bowler,
               COUNT(*)*1.0 / NULLIF(SUM(CASE WHEN d.wicket_kind IS NOT NULL THEN 1 ELSE 0 END),0) AS strike_rate
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, d.bowler
        HAVING SUM(CASE WHEN d.wicket_kind IS NOT NULL THEN 1 ELSE 0 END) >= 10
        ORDER BY strike_rate ASC
        LIMIT 20;
    """),
    # 11
    ("11_top_partnerships_per_format", """
        SELECT m.match_type, d.match_id, d.inning_number, d.batsman, d.non_striker, SUM(d.runs_total) AS partnership_runs
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, d.match_id, d.inning_number, d.batsman, d.non_striker
        ORDER BY partnership_runs DESC
        LIMIT 20;
    """),
    # 12
    ("12_matches_with_most_boundaries", """
        SELECT m.match_id, m.match_type, COUNT(*) AS boundaries
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE runs_batsman IN (4,6)
        GROUP BY m.match_id, m.match_type
        ORDER BY boundaries DESC
        LIMIT 20;
    """),
    # 13
    ("13_most_extras_given_per_format", """
        SELECT m.match_type, d.bowler, SUM(d.runs_extras) AS extras
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, d.bowler
        ORDER BY extras DESC
        LIMIT 20;
    """),
    # 14
    ("14_fastest_fifties", """
        WITH batter_progress AS (
            SELECT m.match_type, d.match_id, d.batsman,
                   SUM(runs_batsman) OVER (PARTITION BY m.match_type, d.match_id, d.batsman ORDER BY d.inning_number, d.over, d.ball) AS cum_runs,
                   ROW_NUMBER() OVER (PARTITION BY m.match_type, d.match_id, d.batsman ORDER BY d.inning_number, d.over, d.ball) AS ball_num
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
        )
        SELECT match_type, batsman, MIN(ball_num) AS balls_to_50
        FROM batter_progress
        WHERE cum_runs >= 50
        GROUP BY match_type, batsman
        ORDER BY balls_to_50 ASC
        LIMIT 20;
    """),
    # 15
    ("15_highest_individual_score_per_format", """
        SELECT match_type, batsman, MAX(runs_scored) AS highest_score
        FROM (
            SELECT m.match_type, d.batsman, d.match_id, SUM(runs_batsman) AS runs_scored
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            GROUP BY m.match_type, d.match_id, d.batsman
        )
        GROUP BY match_type, batsman
        ORDER BY highest_score DESC
        LIMIT 20;
    """),
    # 16
    ("16_bowlers_best_economy_rate", """
        SELECT m.match_type, d.bowler,
               SUM(runs_total)*6.0 / COUNT(*) AS economy_rate
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        GROUP BY m.match_type, d.bowler
        HAVING COUNT(*) >= 60
        ORDER BY economy_rate ASC
        LIMIT 20;
    """),
    # 17
    ("17_matches_with_most_wickets", """
        SELECT m.match_id, m.match_type, COUNT(*) AS total_wickets
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE wicket_kind IS NOT NULL
        GROUP BY m.match_id, m.match_type
        ORDER BY total_wickets DESC
        LIMIT 20;
    """),
    # 18
    ("18_batsmen_with_most_ducks", """
        SELECT m.match_type, batsman, COUNT(*) AS ducks
        FROM (
            SELECT m.match_type, d.match_id, d.batsman, SUM(runs_batsman) AS runs_innings
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            GROUP BY m.match_type, d.match_id, d.inning_number, d.batsman
        )
        WHERE runs_innings = 0
        GROUP BY match_type, batsman
        ORDER BY ducks DESC
        LIMIT 20;
    """),
    # 19
    ("19_teams_with_most_matches_played", """
        SELECT team, COUNT(*) AS matches_played
        FROM (
            SELECT team1 AS team FROM matches
            UNION ALL
            SELECT team2 AS team FROM matches
        )
        GROUP BY team
        ORDER BY matches_played DESC
        LIMIT 20;
    """),
    # 20
    ("20_teams_with_most_wins", """
        SELECT winner AS team, COUNT(*) AS wins
        FROM matches
        WHERE winner <> ''
        GROUP BY winner
        ORDER BY wins DESC
        LIMIT 20;
    """),
# 21
    ("21_batting_performance_trends", """
        SELECT d.batsman AS player, m.match_type,
               COUNT(DISTINCT d.match_id) AS matches_played,
               SUM(d.runs_batsman) AS total_runs,
               ROUND(SUM(d.runs_batsman)*1.0 / COUNT(DISTINCT d.match_id),2) AS avg_runs_per_match,
               SUM(CASE WHEN d.runs_batsman = 4 THEN 1 ELSE 0 END) AS total_fours,
               SUM(CASE WHEN d.runs_batsman = 6 THEN 1 ELSE 0 END) AS total_sixes
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE d.batsman <> ''
        GROUP BY d.batsman, m.match_type
        ORDER BY total_runs DESC
        LIMIT 10;
    """),

    # 22
    ("22_bowling_performance_trends", """
        SELECT d.bowler AS player, m.match_type,
               COUNT(DISTINCT d.match_id) AS matches_played,
               SUM(CASE WHEN d.wicket_kind IS NOT NULL AND LOWER(d.wicket_kind) NOT LIKE 'run out%' THEN 1 ELSE 0 END) AS total_wickets,
               SUM(d.runs_total) AS runs_conceded,
               COUNT(*) AS balls_bowled,
               ROUND(SUM(d.runs_total)*6.0 / COUNT(*),2) AS economy_rate,
               ROUND(COUNT(*)*1.0 / NULLIF(SUM(CASE WHEN d.wicket_kind IS NOT NULL THEN 1 ELSE 0 END),0),2) AS strike_rate
        FROM deliveries d
        JOIN matches m ON m.match_id = d.match_id
        WHERE d.bowler <> ''
        GROUP BY d.bowler, m.match_type
        HAVING total_wickets >= 10
        ORDER BY total_wickets DESC
        LIMIT 10;
    """),

    # 23
    ("23_match_outcomes_by_team", """
        WITH teams AS (
            SELECT match_id, match_type, team1 AS team FROM matches
            UNION ALL
            SELECT match_id, match_type, team2 AS team FROM matches
        ),
        outcomes AS (
            SELECT t.match_type, t.team,
                   COUNT(*) AS matches_played,
                   SUM(CASE WHEN m.winner = t.team THEN 1 ELSE 0 END) AS matches_won,
                   SUM(CASE WHEN m.winner <> t.team AND m.winner <> '' THEN 1 ELSE 0 END) AS matches_lost,
                   SUM(CASE WHEN m.winner = '' THEN 1 ELSE 0 END) AS matches_drawn
            FROM teams t
            JOIN matches m ON m.match_id = t.match_id
            GROUP BY t.match_type, t.team
        )
        SELECT team, match_type, matches_played, matches_won, matches_lost, matches_drawn,
               ROUND(matches_won * 100.0 / matches_played,2) AS win_percentage
        FROM outcomes
        ORDER BY win_percentage DESC;
    """),

    # 24
    ("24_win_loss_across_formats", """
        SELECT match_type,
               COUNT(*) AS total_matches,
               SUM(CASE WHEN winner <> '' THEN 1 ELSE 0 END) AS matches_with_result,
               SUM(CASE WHEN winner = '' THEN 1 ELSE 0 END) AS matches_drawn
        FROM matches
        GROUP BY match_type;
    """),

    # 25
    ("25_comparative_team_statistics", """
        WITH matches_played AS (
            SELECT team1 AS team, match_type FROM matches
            UNION ALL
            SELECT team2 AS team, match_type FROM matches
        ),
        team_stats AS (
            SELECT mp.team, mp.match_type,
                   COUNT(*) AS matches_played,
                   SUM(CASE WHEN m.winner = mp.team THEN 1 ELSE 0 END) AS matches_won
            FROM matches_played mp
            JOIN matches m ON (m.team1 = mp.team OR m.team2 = mp.team) AND m.match_type = mp.match_type
            GROUP BY mp.team, mp.match_type
        )
        SELECT team, match_type, matches_played, matches_won,
               ROUND(matches_won*100.0/matches_played,2) AS win_percentage
        FROM team_stats
        ORDER BY win_percentage DESC;
    """),

    # 26
    ("26_comparative_player_statistics", """
        WITH batting AS (
            SELECT d.batsman AS player, m.match_type,
                   SUM(d.runs_batsman) AS runs,
                   COUNT(DISTINCT d.match_id) AS matches
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            WHERE d.batsman <> ''
            GROUP BY d.batsman, m.match_type
        ),
        bowling AS (
            SELECT d.bowler AS player, m.match_type,
                   SUM(CASE WHEN d.wicket_kind IS NOT NULL AND LOWER(d.wicket_kind) NOT LIKE 'run out%' THEN 1 ELSE 0 END) AS wickets
            FROM deliveries d
            JOIN matches m ON m.match_id = d.match_id
            WHERE d.bowler <> ''
            GROUP BY d.bowler, m.match_type
        )
        SELECT COALESCE(b.player, bw.player) AS player,
               COALESCE(b.match_type, bw.match_type) AS match_type,
               COALESCE(b.runs,0) AS total_runs,
               COALESCE(b.matches,0) AS matches_played,
               COALESCE(bw.wickets,0) AS total_wickets
        FROM batting b
        FULL OUTER JOIN bowling bw
        ON b.player = bw.player AND b.match_type = bw.match_type
        ORDER BY total_runs DESC, total_wickets DESC
        LIMIT 10;
    """)
]

for name, sql in queries:
    run_query(name, sql)