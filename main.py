# main.py
import streamlit as st

st.set_page_config(page_title="Cricbuzz LiveStats", layout="wide")
st.title("🏏 Cricbuzz LiveStats")

st.sidebar.title("Navigation")
page = st.sidebar.selectbox("Go to", ["Home", "Live Matches", "Top Players", "SQL Analytics", "CRUD"])

if page == "Home":
    from pages.home import show_home
    show_home()
elif page == "Live Matches":
    from pages.live_matches import show_live_matches
    show_live_matches()
elif page == "Top Players":
    from pages.top_players import show_top_players
    show_top_players()
elif page == "SQL Analytics":
    from pages.sql_analytics import show_sql_analytics
    show_sql_analytics()
elif page == "CRUD":
    from pages.crud import show_crud
    show_crud()
