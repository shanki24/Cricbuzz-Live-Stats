# pages/top_players.py
import streamlit as st

def show_top_players():
    st.header("Top Players")
    st.write("Top players will appear here.")


# pages/top_players.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db_connection import get_connection
import pandas as pd

def show_top_players():
    st.header("Top Player Stats (sample)")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    # Simple example: top 10 batting stats (assuming stat_type='runs_total' exists)
    cur.execute("SELECT p.player_name, s.stat_value FROM stats s JOIN players p ON s.player_id=p.player_id WHERE s.stat_type='runs_total' ORDER BY CAST(s.stat_value AS UNSIGNED) DESC LIMIT 10")
    rows = cur.fetchall()
    st.table(rows)
    cur.close()
    conn.close()
