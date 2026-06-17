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

st.title("Intelligent JoSAA Preference Engine")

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
    app_mode = st.radio("Counseling Phase", ["Choice List Builder", "Live Round Tracker"])
    st.divider()

    st.header("Applicant Profile")
    jee_main_rank = st.number_input("JEE Mains Rank (For NITs, IIITs and GFTIs)", min_value=1, value=15000, step=100)
    is_adv_qualified = st.checkbox("I qualified for JEE Advanced")
    jee_adv_rank = None
    if is_adv_qualified:
        jee_adv_rank = st.number_input("JEE Advanced Rank (For IITs)", min_value=1, value=6000, step=100)
        
    col1, col2 = st.columns(2)
    with col1: 
        category = st.selectbox("Category", ["OPEN", "OBC-NCL", "SC", "ST", "EWS"])
    with col2: 
        all_states_list = [
            "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh", "Chhattisgarh", 
            "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", 
            "Kerala", "Madhya Pradesh", "Maharashtra", "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", 
            "Telangana", "Uttar Pradesh", "Uttarakhand", "West Bengal"
        ]
        home_state = st.selectbox("Home State", all_states_list)
    gender = st.selectbox("Gender", ["GENDER-NEUTRAL", "FEMALE-ONLY (INCLUDING SUPERNUMERARY)"])
    
    st.divider()
    st.header("Hard Filters")
    preferred_states = st.multiselect("Allowed States (Leave blank for all)", ["Delhi", "Maharashtra", "Karnataka", "Tamil Nadu", "Telangana", "Uttar Pradesh", "West Bengal", "Gujarat", "Rajasthan", "Madhya Pradesh", "Odisha", "Bihar", "Assam", "Punjab", "Haryana"])
    require_permanent = st.checkbox("Require Permanent Campus Only")

# ==========================================
# 2. MAIN UI: STRATEGY & TARGETS
# ==========================================
if app_mode == "Choice List Builder":
    st.subheader("Step 1: Counseling Strategy")
    preferred_branches = st.multiselect("Select Target Branches", branches, placeholder="Search branches...")

    if not preferred_branches:
        st.info("Please enter your JEE rank and select your target branches to generate your strategy.")
        st.stop()

    # ==========================================
    # 3. GENERATE & PROCESS DATA
    # ==========================================
    if st.button("Generate Strategy List", type="primary", use_container_width=True):
        with st.spinner("Analyzing historical momentum and calculating probabilities for Final Round..."):
            
            payload = {
                "jee_main_rank": jee_main_rank,
                "jee_adv_rank": jee_adv_rank, 
                "category": category, 
                "home_state": home_state,
                "gender": gender, 
                "round_number": 6,
                "preferred_branches": preferred_branches, 
                "preferred_states": preferred_states,
                "require_permanent": require_permanent
            }
            
            try:
                response = requests.post("http://127.0.0.1:5000/generate-list", json=payload)
                if response.status_code == 200:
                    results = response.json()
                    df = pd.DataFrame(results)
                        
                    st.success(f"Generated {len(df)} highly optimized choices!")
                    st.info("Pro Tip: Your list is sorted with your hardest-to-get 'Dreams' at the top, and your 'Safe' backups at the bottom. This is the mathematically correct way to submit your choices to JoSAA.")
                        
                    # --- Rich Dataframe with Sparklines ---
                    # --- Define Color Formatting Function ---
                    def style_status(row):
                        val = row["Status"]
                        if "Safe" in val:
                            return ["background-color: #d4edda; color: #155724"] * len(row)  # Light Green
                        elif "Borderline" in val:
                            return ["background-color: #fff3cd; color: #856404"] * len(row)  # Light Yellow
                        elif "Reach" in val:
                            return ["background-color: #f8d7da; color: #721c24"] * len(row)  # Light Red
                        return [""] * len(row)

                    # Apply the styling map to the dataframe rows
                    styled_df = df.style.apply(style_status, axis=1)

                    # --- Rich Dataframe with Sparklines and Colored Rows ---
                    st.dataframe(
                        styled_df,  # Pass the styled dataframe here instead of the raw df
                        column_config={
                            "Probability": st.column_config.ProgressColumn(
                                "Win Probability",
                                help="Your mathematical chances of getting this seat.",
                                format="%f%%",
                                min_value=0,
                                max_value=100,
                            ),
                            "Trend": st.column_config.LineChartColumn(
                                "3-Year Trend",
                                help="Closing rank trajectory over the last 3 years (Left to Right)."
                            )
                        },
                        use_container_width=True,
                        hide_index=True
                    )
                        
                    # Download Button
                    st.divider()
                    csv_data = df.to_csv(index=False).encode('utf-8')
                    adv_label = f"_Adv_{jee_adv_rank}" if jee_adv_rank else ""
                    st.download_button(
                        label="Download Master List as CSV",
                        data=csv_data,
                        file_name=f"JoSAA_Strategy_Main_{jee_main_rank}{adv_label}_R6.csv",
                        mime="text/csv",
                        type="secondary",
                        use_container_width=True
                    )
                    
                # --- Graceful Error Handling ---
                elif response.status_code == 404:
                    st.warning(response.json().get("error"))
                else:
                    st.error("Backend Error: " + response.json().get("error", "Unknown error"))
                        
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to backend. Is python api.py running?")

elif app_mode == "Live Round Tracker":
    st.header("Live Round Action Plan")
    st.markdown("Enter your currently allotted seat and your desired upgrade to get a mathematically backed Freeze, Float, or Slide command.")
    
    df_raw = pd.read_csv("clean_cutoffs.csv")
    colleges = sorted(df_raw['institute_name'].unique().tolist())
    
    st.subheader("Your Current Status")
    colA, colB = st.columns(2)
    with colA:
        current_college = st.selectbox("Currently Allotted Institute", colleges)
    with colB:
        current_branches = sorted(df_raw[df_raw['institute_name'] == current_college]['branch_name'].unique().tolist())
        current_branch = st.selectbox("Currently Allotted Branch", current_branches)
    
    st.subheader("Your Desired Upgrade")
    colC, colD = st.columns(2)
    with colC:
        target_college = st.selectbox("Target Institute", colleges, index=colleges.index(current_college) if current_college in colleges else 0)
    with colD:
        target_branches = sorted(df_raw[df_raw['institute_name'] == target_college]['branch_name'].unique().tolist())
        target_branch = st.selectbox("Target Branch", target_branches)
        
    if st.button("Analyze Upgrade Chances", type="primary", use_container_width=True):
        with st.spinner("Calculating Round 6 trajectory..."):
            payload = {
                "jee_main_rank": jee_main_rank,
                "jee_adv_rank": jee_adv_rank,
                "category": category, 
                "home_state": home_state,
                "gender": gender,
                "current_college": current_college, 
                "current_branch": current_branch,
                "target_college": target_college, 
                "target_branch": target_branch
            }
            
            try:
                response = requests.post("http://127.0.0.1:5000/evaluate-upgrade", json=payload)
                
                if response.status_code == 200:
                    result = response.json()
                    
                    st.divider()
                    st.subheader("Counsellor's Verdict")
                    
                    metric_col1, metric_col2, metric_col3 = st.columns(3)
                    metric_col1.metric("Target Predicted Cutoff", result['target_cutoff'])
                    metric_col2.metric("Win Probability", f"{result['probability']}%")
                    metric_col3.metric("Recommended Action", result['action'].split()[0])
                    
                    if "FREEZE" in result['action']:
                        st.error(f"### {result['action']}\n{result['reason']}")
                    elif "SLIDE" in result['action']:
                        st.warning(f"### {result['action']}\n{result['reason']}")
                    else:
                        st.success(f"### {result['action']}\n{result['reason']}")
                else:
                    try:
                        error_msg = response.json().get("error", "Failed to analyze.")
                        st.error(error_msg)
                    except:
                        st.error(f"Backend Server Error (Status {response.status_code}).")
                        
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to backend. Is python api.py running?")