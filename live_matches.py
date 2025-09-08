# pages/live_matches.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.api_handler import get_recent_matches
from utils.db_connection import get_connection
import pandas as pd

def show_live_matches():
    st.header("Live / Recent Matches")
    st.write("Fetching recent matches from Cricbuzz API...")
    try:
        data = get_recent_matches()
    except Exception as e:
        st.error(f"API error: {e}")
        return

    rows = []
    for tmatch in data.get('typeMatches', []):
        for sm in tmatch.get('seriesMatches', []):
            for m in sm.get('seriesAdWrapper', {}).get('matches', []):
                mi = m.get('matchInfo', {})
                rows.append({
                    "match_id": mi.get('matchId'),
                    "desc": mi.get('matchDesc'),
                    "format": mi.get('matchFormat'),
                    "start": mi.get('startDate'),
                    "team1": mi.get('team1', {}).get('teamName'),
                    "team2": mi.get('team2', {}).get('teamName'),
                    "state": mi.get('stateTitle'),
                })
    df = pd.DataFrame(rows)
    st.dataframe(df.head(50))

    # Optional: select a match to show details
    match_id = st.text_input("Enter match_id to show details (copy from table)")
    if match_id:
        # find match and display json
        entry = next((r for r in rows if str(r['match_id'])==str(match_id)), None)
        if entry:
            st.json(entry)
        else:
            st.warning("match not found in the current batch.")


