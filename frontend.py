import streamlit as st
import pandas as pd
import requests

# --- PAGE CONFIG ---
st.set_page_config(page_title="JoSAA Preference Engine", layout="wide")

st.markdown("""
    <style>
    .main .block-container { padding-top: 2rem; }
    .stMultiSelect [data-baseweb="select"] li { white-space: normal !important; word-wrap: break-word !important; }
    span[data-baseweb="tag"] { height: auto !important; min-height: 32px !important; white-space: normal !important; padding-top: 6px !important; padding-bottom: 6px !important; align-items: center !important; }
    span[data-baseweb="tag"] span { white-space: normal !important; word-wrap: break-word !important; overflow: visible !important; text-overflow: clip !important; max-width: 100% !important; }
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
# 1. SIDEBAR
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
        
    category = st.selectbox("Category", ["OPEN", "OBC-NCL", "SC", "ST", "EWS"])
    
    # NEW: Reverted back to Home State
    all_states_list = [
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh", "Chhattisgarh", 
        "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", 
        "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", 
        "Puducherry", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", 
        "Uttarakhand", "West Bengal"
    ]
    home_state = st.selectbox("Home State", all_states_list)
    
    gender = st.selectbox("Gender", ["GENDER-NEUTRAL", "FEMALE-ONLY (INCLUDING SUPERNUMERARY)"])
    
    st.divider()
    st.header("Hard Filters")
    preferred_states = st.multiselect("Allowed States (Leave blank for all)", ["Delhi", "Maharashtra", "Karnataka", "Tamil Nadu", "Telangana", "Uttar Pradesh", "West Bengal", "Gujarat", "Rajasthan", "Madhya Pradesh", "Odisha", "Bihar", "Assam", "Punjab", "Haryana"])
    require_permanent = st.checkbox("Require Permanent Campus Only")

# ==========================================
# 2. MAIN UI: STRATEGY
# ==========================================
if app_mode == "Choice List Builder":
    st.subheader("Step 1: Counseling Strategy")
    
    preferred_branches = st.multiselect("Select Target Branches", branches, placeholder="Search branches...")

    if not preferred_branches:
        st.info("Please enter your JEE rank and select your target branches to generate your strategy.")
        st.stop()

    if st.button("Generate Strategy List", type="primary", use_container_width=True):
        with st.spinner("Analyzing historical momentum and executing tier-based sorting..."):
            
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
                API_URL = "https://josaa-ml-counsellor.onrender.com"

                response = requests.post(f"{API_URL}/generate-list", json=payload)
                if response.status_code == 200:
                    results = response.json()
                    df = pd.DataFrame(results)
                    
                    # --- DYNAMIC GROUPING ENGINE ---
                    df['Is Preferred'] = df['Branch'].isin(preferred_branches)
                    df_preferred = df[df['Is Preferred']].copy()
                    target_colleges = df_preferred['Institute'].unique()
                    df_other = df[(~df['Is Preferred']) & (df['Institute'].isin(target_colleges))].copy()

                    df_preferred.drop(columns=['Is Preferred', 'Score'], errors='ignore', inplace=True)
                    df_other.drop(columns=['Is Preferred', 'Score'], errors='ignore', inplace=True)
                    
                    st.success(f"Strategy Generated! Found {len(df_preferred)} preferred matches and {len(df_other)} alternative options.")
                    
                    # --- Styling Function ---
                    def style_status(val):
                        if "Safe" in str(val): return "background-color: rgba(40, 167, 69, 0.15); color: #0f5132; font-weight: 700;" 
                        elif "Borderline" in str(val): return "background-color: rgba(255, 193, 7, 0.20); color: #664d03; font-weight: 700;" 
                        elif "Reach" in str(val): return "background-color: rgba(220, 53, 69, 0.15); color: #842029; font-weight: 700;" 
                        return ""
                    
                    col_config = {
                        "Branch": st.column_config.TextColumn("Branch", width="large"),
                        "Probability": st.column_config.ProgressColumn("Win Probability", format="%f%%", min_value=0, max_value=100),
                        "Trend": st.column_config.LineChartColumn("3-Year Trend")
                    }

                    # --- SECTION 1: Preferred Branches ---
                    st.markdown("### Your Preferred Branches")
                    if not df_preferred.empty:
                        try: styled_pref = df_preferred.style.map(style_status, subset=["Status"])
                        except AttributeError: styled_pref = df_preferred.style.applymap(style_status, subset=["Status"])
                        st.dataframe(styled_pref, column_config=col_config, use_container_width=True, hide_index=True)
                    else:
                        st.warning("No matches found for your strict branch preferences. Check the alternatives below!")

                    # --- SECTION 2: Discovery Engine (Other Branches) ---
                    st.markdown("### Other Available Branches (Same Colleges)")
                    if not df_other.empty:
                        with st.expander("Explore alternative branches & safety options at your target institutes", expanded=False):
                            st.info("Counselor Note: You might not have selected these branches, but they are available at the same tier of colleges as your preferred list. Consider adding them as safety nets.")
                            try: styled_oth = df_other.style.map(style_status, subset=["Status"])
                            except AttributeError: styled_oth = df_other.style.applymap(style_status, subset=["Status"])
                            st.dataframe(styled_oth, column_config=col_config, use_container_width=True, hide_index=True)
                    else:
                        st.write("No alternative branches available at these institutes.")
                        
                    # Master CSV Download
                    st.divider()
                    csv_data = df.to_csv(index=False).encode('utf-8')
                    adv_label = f"_Adv_{jee_adv_rank}" if jee_adv_rank else ""
                    st.download_button(
                        label="Download Complete Master List as CSV",
                        data=csv_data,
                        file_name=f"JoSAA_Strategy_{jee_main_rank}{adv_label}_R6.csv",
                        mime="text/csv",
                        type="secondary",
                        use_container_width=True
                    )
                    
                elif response.status_code == 404:
                    st.warning(response.json().get("error"))
                else:
                    try:
                        error_msg = response.json().get("error", "Unknown error")
                    except Exception:
                        error_msg = f"Server crashed with status code {response.status_code}. Check the API terminal for the exact python traceback."
                    st.error(f"Backend Error: {error_msg}")
                        
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to backend. Is python api.py running?")

elif app_mode == "Live Round Tracker":
    st.header("Live Round Action Plan")
    st.markdown("Enter your currently allotted seat and your desired upgrade to get a mathematically backed Freeze, Float, or Slide command.")
    
    df_raw = pd.read_csv("clean_cutoffs.csv")
    colleges = sorted(df_raw['institute_name'].unique().tolist())
    
    st.subheader("Your Current Status")
    current_college = st.selectbox("Currently Allotted Institute", colleges)
    current_branches = sorted(df_raw[df_raw['institute_name'] == current_college]['branch_name'].unique().tolist())
    current_branch = st.selectbox("Currently Allotted Branch", current_branches)
    
    st.divider()
    
    st.subheader("Your Desired Upgrade")
    target_college = st.selectbox("Target Institute", colleges, index=colleges.index(current_college) if current_college in colleges else 0)
    target_branches = sorted(df_raw[df_raw['institute_name'] == target_college]['branch_name'].unique().tolist())
    target_branch = st.selectbox("Target Branch", target_branches)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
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
                API_URL = "https://josaa-ml-counsellor.onrender.com"
                response = requests.post(f"{API_URL}/evaluate-upgrade", json=payload)
                if response.status_code == 200:
                    result = response.json()
                    st.divider()
                    st.subheader("Counsellor's Verdict")
                    metric_col1, metric_col2, metric_col3 = st.columns(3)
                    metric_col1.metric("Target Predicted Cutoff", result['target_cutoff'])
                    metric_col2.metric("Win Probability", f"{result['probability']}%")
                    metric_col3.metric("Recommended Action", result['action'].split()[0])
                    
                    if "FREEZE" in result['action']: st.error(f"### {result['action']}\n{result['reason']}")
                    elif "SLIDE" in result['action']: st.warning(f"### {result['action']}\n{result['reason']}")
                    else: st.success(f"### {result['action']}\n{result['reason']}")
                else:
                    try: 
                        st.error(response.json().get("error", "Failed to analyze."))
                    except: 
                        st.error(f"Backend Server Error (Status {response.status_code}).")
            except requests.exceptions.ConnectionError:
                st.error("Could not connect to backend. Is python api.py running?")