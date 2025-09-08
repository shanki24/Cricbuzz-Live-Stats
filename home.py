import streamlit as st

def show_home():
    st.header("📊 Real-Time Cricket Insights & SQL-Based Analytics")

    st.markdown("""
    Welcome to **Cricbuzz LiveStats**, an interactive cricket analytics dashboard  
    powered by the Cricbuzz API, SQL, and Streamlit.

    ### 🎯 Problem Statement
    Build a comprehensive platform that integrates live cricket data with a SQL database 
    to deliver:
    - ⚡ Real-time match updates  
    - 📊 Detailed player & team statistics  
    - 🔍 SQL-driven analytics  
    - 🛠 Full CRUD operations for data management  

    ### 💼 Business Use Cases
    - 📺 **Sports Media & Broadcasting**: Real-time insights for commentary & analysis  
    - 🎮 **Fantasy Cricket Platforms**: Player performance & head-to-head stats  
    - 📈 **Cricket Analytics Firms**: Advanced data-driven modeling  
    - 🎓 **Educational Institutions**: SQL practice with real-world cricket data  
    - 🎲 **Sports Betting & Predictions**: Venue, form, and performance trends  

    ### 🗂 Navigation
    Use the sidebar to explore:
    - 🏟 **Live Matches** – Ongoing match details with scorecards  
    - 🏅 **Top Player Stats** – Batting & bowling records  
    - 📑 **SQL Analytics** – 25+ curated queries for cricket insights  
    - 🛠 **CRUD** – Add, update, or delete records from the database  

    ---
    👨‍💻 *Tech Stack*: Python • SQL • Streamlit • REST API • Pandas  
    """)

    st.info("Tip: Start with **Live Matches** to see real-time Cricbuzz updates!")
