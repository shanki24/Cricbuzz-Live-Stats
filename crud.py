# pages/crud.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from utils.db_connection import get_connection

def show_crud():
    st.header("Players CRUD")
    action = st.selectbox("Action", ["Create", "Read", "Update", "Delete"])

    conn = get_connection()
    cur = conn.cursor()
    if action == "Create":
        name = st.text_input("Player name")
        pid = st.number_input("Player ID", min_value=1, step=1)
        if st.button("Create"):
            cur.execute("INSERT INTO players (player_id, player_name) VALUES (%s,%s) ON DUPLICATE KEY UPDATE player_name=VALUES(player_name)", (pid, name))
            conn.commit()
            st.success("Player created/updated")
    elif action == "Read":
        cur.execute("SELECT player_id, player_name FROM players LIMIT 200")
        rows = cur.fetchall()
        st.table(rows)
    elif action == "Update":
        pid = st.number_input("Player ID to update", min_value=1, step=1)
        name = st.text_input("New name")
        if st.button("Update"):
            cur.execute("UPDATE players SET player_name=%s WHERE player_id=%s", (name, pid))
            conn.commit()
            st.success("Updated")
    elif action == "Delete":
        pid = st.number_input("Player ID to delete", min_value=1, step=1)
        if st.button("Delete"):
            cur.execute("DELETE FROM players WHERE player_id=%s", (pid,))
            conn.commit()
            st.success("Deleted")
    cur.close()
    conn.close()

