import sqlite3

DB_PATH = "cricsheet.db"

def verify_data():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Count matches
    cur.execute("SELECT COUNT(*) FROM matches")
    total_matches = cur.fetchone()[0]

    # Count deliveries
    cur.execute("SELECT COUNT(*) FROM deliveries")
    total_deliveries = cur.fetchone()[0]

    # Sample: matches per type
    cur.execute("""
        SELECT match_type, COUNT(*) 
        FROM matches 
        GROUP BY match_type
    """)
    matches_per_type = cur.fetchall()

    # Sample: Top 5 venues
    cur.execute("""
        SELECT venue, COUNT(*) as cnt 
        FROM matches 
        GROUP BY venue 
        ORDER BY cnt DESC 
        LIMIT 5
    """)
    top_venues = cur.fetchall()

    conn.close()

    print("\n📊 Verification Report:")
    print(f"Total matches: {total_matches}")
    print(f"Total deliveries: {total_deliveries}")
    print("\nMatches by type:")
    for mtype, count in matches_per_type:
        print(f"  {mtype}: {count}")

    print("\nTop 5 venues:")
    for venue, cnt in top_venues:
        print(f"  {venue}: {cnt}")

if __name__ == "__main__":
    verify_data()