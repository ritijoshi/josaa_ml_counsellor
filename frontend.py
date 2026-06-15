import streamlit as st
import pandas as pd
import requests

# --- PAGE CONFIG ---
st.set_page_config(page_title="JoSAA Preference Engine", page_icon="🎓", layout="wide")

st.markdown("""
    <style>
    .main .block-container { padding-top: 2rem; }
    </style>
""", unsafe_allow_html=True)

st.title("🎓 Intelligent JoSAA Preference Engine")

@st.cache_data
def load_data():
    df = pd.read_csv("clean_cutoffs.csv")
    branches = sorted(df['branch_name'].unique().tolist())
    return branches

branches = load_data()

# ==========================================
# 1. SIDEBAR (Only Profile & Hard Filters)
# ==========================================
with st.sidebar:
    st.header("👤 Applicant Profile")
    student_rank = st.number_input("JEE Rank", min_value=1, value=5000, step=100)
    col1, col2 = st.columns(2)
    with col1: category = st.selectbox("Category", ["OPEN", "OBC-NCL", "SC", "ST", "EWS"])
    with col2: quota = st.selectbox("Quota", ["OS", "HS", "AI"])
    gender = st.selectbox("Gender", ["GENDER-NEUTRAL", "FEMALE-ONLY (INCLUDING SUPERNUMERARY)"])
    
    st.divider()
    st.header("🛑 Hard Filters")
    preferred_states = st.multiselect("Allowed States (Leave blank for all)", ["Delhi", "Maharashtra", "Karnataka", "Tamil Nadu", "Telangana", "Uttar Pradesh", "West Bengal", "Gujarat", "Rajasthan", "Madhya Pradesh", "Odisha", "Bihar", "Assam", "Punjab", "Haryana"])
    require_permanent = st.checkbox("Require Permanent Campus Only")

# ==========================================
# 2. MAIN UI: STRATEGY & TARGETS
# ==========================================
st.subheader("Step 1: Counseling Strategy")
colA, colB = st.columns([1, 2])

with colA:
    # Dropdown for rounds, supporting flexible round counts
    round_options = ["Round 1", "Round 2", "Round 3", "Round 4", "Round 5", "Round 6 (Final)"]
    selected_round_str = st.selectbox("Target JoSAA Round", round_options, index=5)
    selected_round = int(selected_round_str.split()[1]) # Extracts the number

with colB:
    preferred_branches = st.multiselect("Select Target Branches", branches, placeholder="Search branches...")

if not preferred_branches:
    st.info("👈 Please enter your JEE rank and select your target branches to generate your strategy.")
    st.stop()

# ==========================================
# 3. GENERATE & PROCESS DATA
# ==========================================
if st.button("🚀 Generate Strategy List", type="primary", use_container_width=True):
    with st.spinner(f"Analyzing historical momentum and calculating probabilities for Round {selected_round}..."):
        
        payload = {
            "student_rank": student_rank, "category": category, "quota": quota,
            "gender": gender, "round_number": selected_round,
            "preferred_branches": preferred_branches, "preferred_states": preferred_states,
            "require_permanent": require_permanent
        }
        
        try:
            response = requests.post("http://127.0.0.1:5000/generate-list", json=payload)
            result_list = response.json()
            
            if not result_list:
                st.error("No colleges found matching these exact filters.")
                st.stop()
                
            display_data = []
            
            # --- DATA PROCESSING FOR UI ---
            for item in result_list:
                prob = item['probability']
                trend_val = item['trend']
                
                # Zone 1: Chance categorization
                if prob >= 75: 
                    chance = "Safe"
                    chance_icon = "🟢"
                elif prob >= 40: 
                    chance = "Borderline"
                    chance_icon = "🟡"
                else: 
                    chance = "Reach"
                    chance_icon = "🔴"
                    
                # Zone 2: Trend Calculation
                # (Negative trend means the rank number is dropping -> getting more competitive)
                if trend_val < -20: trend_tag = "Rising ↑"
                elif trend_val > 20: trend_tag = "Falling ↓"
                else: trend_tag = "Stable →"
                
                display_data.append({
                    "Institute": item['institute_name'],
                    "Branch": item['branch_name'],
                    "Seat Type": item['seat_type'],
                    "Closing Rank": item['predicted_cutoff'],
                    "Win %": f"{prob}%",
                    "Trend": trend_tag,
                    "Chance": f"{chance_icon} {chance}",
                    "_raw_prob": prob,       # Hidden column for logic
                    "_raw_trend": trend_val  # Hidden column for logic
                })
                
            df = pd.DataFrame(display_data)

            # ==========================================
            # ZONE 3: THE STRATEGY PANEL
            # ==========================================
            st.divider()
            st.header("🧠 Your Choice-Filling Strategy")
            st.markdown("Based on ML momentum analysis, here is how you should structure your JoSAA application:")
            
            tab1, tab2, tab3 = st.tabs(["🛡️ Safe Backups", "⚡ Early Round Targets", "🔭 Reach & Watchlist"])
            
            with tab1:
                st.info("**Strategy:** Place these lower on your list. You are highly likely to get these seats.")
                safe_df = df[df['_raw_prob'] >= 75]
                st.dataframe(safe_df.drop(columns=['_raw_prob', '_raw_trend']), hide_index=True, use_container_width=True)

            with tab2:
                st.warning("**Strategy:** These are borderline matches getting MORE competitive. Apply aggressively in early rounds.")
                # Borderline AND Rising competition (Negative trend)
                early_df = df[(df['_raw_prob'] >= 40) & (df['_raw_prob'] < 75) & (df['_raw_trend'] < 0)]
                st.dataframe(early_df.drop(columns=['_raw_prob', '_raw_trend']), hide_index=True, use_container_width=True)

            with tab3:
                st.error("**Strategy:** These are out of reach normally, but cutoffs are FALLING. Keep them at the top of your list just in case.")
                # Reach AND Falling competition (Positive trend)
                watch_df = df[(df['_raw_prob'] < 40) & (df['_raw_trend'] > 0)]
                st.dataframe(watch_df.drop(columns=['_raw_prob', '_raw_trend']), hide_index=True, use_container_width=True)

            # ==========================================
            # ZONE 1 & 2: THE MASTER COLLEGE LIST
            # ==========================================
            st.divider()
            st.header("📋 Master College List")
            
            # Clean dataframe for display
            display_df = df.drop(columns=['_raw_prob', '_raw_trend'])
            
            # Pandas Styling to color-code the background of the Chance column
            def color_chance(val):
                if '🟢' in val: return 'background-color: rgba(39, 174, 96, 0.2)'
                if '🟡' in val: return 'background-color: rgba(241, 196, 15, 0.2)'
                if '🔴' in val: return 'background-color: rgba(231, 76, 60, 0.2)'
                return ''
                
            styled_df = display_df.style.map(color_chance, subset=['Chance'])
            
            st.dataframe(styled_df, hide_index=True, use_container_width=True, height=500)

            # ==========================================
            # THE DOWNLOAD BUTTON
            # ==========================================
            st.divider()
            csv_data = display_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Master List as CSV",
                data=csv_data,
                file_name=f"JoSAA_Strategy_Rank_{student_rank}_R{selected_round}.csv",
                mime="text/csv",
                type="secondary",
                use_container_width=True
            )

        except requests.exceptions.ConnectionError:
            st.error("🚨 Could not connect to the backend API. Is `python api.py` running?")