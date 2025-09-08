# pages/sql_analytics.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db_connection import get_connection
import pandas as pd

PRESET_QUERIES = {
    "1 - Players from India": "SELECT player_name, playing_role, batting_style, bowling_style FROM players WHERE country='India'",
    "2 - Matches last 30 days": """
       SELECT m.match_desc, t1.team_name AS team1, t2.team_name AS team2, v.venue_name, m.start_date
       FROM matches m
       LEFT JOIN teams t1 ON m.team1_id=t1.team_id
       LEFT JOIN teams t2 ON m.team2_id=t2.team_id
       LEFT JOIN venues v ON m.venue_id=v.venue_id
       WHERE m.start_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)
       ORDER BY m.start_date DESC
    """,
    "3 - Venues with capacity of 50000 or more": "SELECT venue_name, city, country, capacity FROM venues WHERE capacity >= 50000 ORDER BY capacity DESC",
    "4 - Matches won by each team": """SELECT t.team_name, COUNT(*) AS total_wins
       FROM matches m
       JOIN teams t ON (
              (m.team1_id = t.team_id AND m.status LIKE CONCAT('%', t.team_name, ' won%'))
           OR (m.team2_id = t.team_id AND m.status LIKE CONCAT('%', t.team_name, ' won%'))
            )
       GROUP BY t.team_name
       ORDER BY total_wins DESC
    """,
    "5 - Last 20 completed matches": """
       SELECT 
           m.match_desc,
           t1.team_name AS team1,
           t2.team_name AS team2,
           SUBSTRING_INDEX(m.status, ' won', 1) AS winning_team,
           TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(m.status, 'by', -1), ' ', 1)) AS victory_margin,
           TRIM(SUBSTRING_INDEX(SUBSTRING_INDEX(m.status, 'by', -1), ' ', -1)) AS victory_type,
           v.venue_name
       FROM matches m
       LEFT JOIN teams t1 ON m.team1_id = t1.team_id
       LEFT JOIN teams t2 ON m.team2_id = t2.team_id
       LEFT JOIN venues v ON m.venue_id = v.venue_id
       WHERE m.status LIKE '%won%'
       ORDER BY m.start_date DESC
       LIMIT 20
    """,    
    "6 - Home vs Away performance": """
       SELECT
           t.team_name,
           t.country AS team_country,
           CASE 
               WHEN v.country = t.country THEN 'Home'
               ELSE 'Away'
           END AS match_location,
           COUNT(*) AS total_wins
       FROM matches m
       JOIN teams t 
         ON (
              (m.team1_id = t.team_id AND m.status LIKE CONCAT('%', t.team_name, ' won%'))
           OR (m.team2_id = t.team_id AND m.status LIKE CONCAT('%', t.team_name, ' won%'))
            )
       JOIN venues v ON m.venue_id = v.venue_id
       GROUP BY t.team_name, t.country, match_location
       ORDER BY t.team_name, match_location
    """    
    

    # Note: Some of the queries I couldn't perform because of the limited data set. It was difficult to import the players from the API. The data players details and stats was not there I tried my best to perform the queries.
}

def show_sql_analytics():
    st.header("SQL Analytics")
    choice = st.selectbox("Choose a query", list(PRESET_QUERIES.keys()))
    if st.button("Run"):
        conn = get_connection()
        df = pd.read_sql(PRESET_QUERIES[choice], conn)
        st.dataframe(df)

