# admin.py
import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Internal Admin | JoSAA", layout="wide")
st.title("⚙️ Operations Dashboard: Campus Management")
st.markdown("Update infrastructure status based on real-time news. Changes reflect instantly on the user-facing Predictor.")

API_BASE = "http://127.0.0.1:5000"

@st.cache_data(ttl=10) # Cache clears every 10 seconds to stay fresh
def fetch_data():
    try:
        response = requests.get(f"{API_BASE}/admin/institutes")
        return pd.DataFrame(response.json())
    except requests.exceptions.ConnectionError:
        return None

df = fetch_data()

if df is None:
    st.error("🚨 Cannot connect to Backend Database. Ensure `api.py` is running.")
else:
    # 1. Create an interactive spreadsheet widget
    st.subheader("Institute Database")
    
    # Configure the table to lock IDs and Names, but turn Status into a Dropdown
    edited_df = st.data_editor(
        df,
        disabled=["id", "name", "inst_type"],
        column_config={
            "campus_status": st.column_config.SelectboxColumn(
                "Campus Status",
                help="Select the current infrastructure status",
                options=["Permanent", "Transit/Construction"],
                required=True
            )
        },
        use_container_width=True,
        hide_index=True
    )

    # 2. The Save Logic
    if st.button("Save Changes to Database", type="primary"):
        with st.spinner("Writing to PostgreSQL..."):
            # Find only the rows where the developer actually changed the dropdown
            changes = edited_df[edited_df['campus_status'] != df['campus_status']]
            
            if changes.empty:
                st.info("No changes detected.")
            else:
                success_count = 0
                for index, row in changes.iterrows():
                    payload = {"id": int(row['id']), "campus_status": row['campus_status']}
                    resp = requests.post(f"{API_BASE}/admin/update-campus", json=payload)
                    if resp.status_code == 200:
                        success_count += 1
                
                st.success(f"Successfully updated {success_count} institutes!")
                st.rerun() # Refresh the page to show the new truth