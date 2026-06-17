from flask import Flask, request, jsonify
import pandas as pd
import joblib
from sqlalchemy import create_engine, text
from constants import CITY_TO_STATE
import numpy as np
from scipy.stats import norm
import os
from dotenv import load_dotenv
from flask import jsonify

load_dotenv()
db_password = os.getenv("DB_PASSWORD")

app = Flask(__name__)

print("Loading Machine Learning Models and Encoders...")
try:
    encoders = joblib.load('encoders.pkl')
    cutoff_model = joblib.load('cutoff_predictor.pkl')
    print("Models loaded successfully! API is ready.")
except Exception as e:
    print(f"Error loading models: {e}")

# Database connection using your exact credentials
db_uri = f'postgresql://postgres:{db_password}@localhost/josaa_predictor'
engine = create_engine(db_uri)

@app.route('/generate-list', methods=['POST'])
def generate_list():
    data = request.json
    jee_main_rank = data.get('jee_main_rank')
    jee_adv_rank = data.get('jee_adv_rank')
    home_state = data.get('home_state')
    preferred_branches = data.get('preferred_branches', [])
    preferred_states = data.get('preferred_states', [])
    require_permanent = data.get('require_permanent', False)
    target_round = data.get('round_number', 6)

    if not preferred_branches:
        return jsonify([])

    # 1. Strictly filter by selected branches in SQL
    if len(preferred_branches) == 1:
        branch_sql = f"='{preferred_branches[0]}'"
    else:
        branch_sql = f"IN {tuple(preferred_branches)}"

    query = f"""
        SELECT 
            i.name AS institute_name, 
            i.inst_type,
            i.location,
            i.campus_status,
            b.full_name AS branch_name
        FROM cutoffs c
        JOIN institutes i ON c.institute_id = i.id
        JOIN branches b ON c.branch_id = b.id
        WHERE b.full_name {branch_sql}
        GROUP BY i.name, i.inst_type, i.location, i.campus_status, b.full_name
    """
    df_all_matches = pd.read_sql(query, engine)
    
    results = []
    
    for index, row in df_all_matches.iterrows():
        college_name = row['institute_name']
        branch_name = row['branch_name']
        
        # 2. Enrichment & Filtering
        city = str(row['location']).upper()
        college_state = CITY_TO_STATE.get(city, "All India")
        campus_status = row['campus_status']
        
        if preferred_states and college_state not in preferred_states:
            continue
        if require_permanent and campus_status != "Permanent":
            continue
            
        # 3. Fetch Historical Data to calculate Velocity and Momentum
        # We query the DB for the last 3 years of this exact course profile
        is_iit = "INDIAN INSTITUTE OF TECHNOLOGY" in college_name
        is_iiit = 'INFORMATION TECHNOLOGY' in college_name
        if is_iit or is_iiit:
            actual_quota = 'AI'
        else:
            actual_quota = 'HS' if college_state == home_state else 'OS'
        history_query = text("""
            SELECT year, closing_rank 
            FROM cutoffs c
            JOIN institutes i ON c.institute_id = i.id
            JOIN branches b ON c.branch_id = b.id
            WHERE i.name = :college 
              AND b.full_name = :branch
              AND c.category = :category
              AND c.quota = :quota
              AND c.gender = :gender
              AND c.round_number = :round_num
            ORDER BY year DESC
            LIMIT 3
        """)
        
        # Safely execute parameterized query
        history_df = pd.read_sql(history_query, engine, params={
            "college": college_name,
            "branch": branch_name,
            "category": data.get('category'),
            "quota": actual_quota,
            "gender": data.get('gender'),
            "round_num": target_round
        })

        if len(history_df) == 0:
            continue
        
        avg_rank, change_recent, change_older, trend = 0, 0, 0, 0
        
        # Apply the feature engineering logic
        if len(history_df) == 3:
            rank_24 = history_df.iloc[0]['closing_rank']
            rank_23 = history_df.iloc[1]['closing_rank']
            rank_22 = history_df.iloc[2]['closing_rank']
            
            change_recent = rank_24 - rank_23
            change_older = rank_23 - rank_22
            avg_rank = (rank_24 + rank_23 + rank_22) / 3
            trend = change_recent - change_older
            
        elif len(history_df) > 0:
            avg_rank = history_df['closing_rank'].mean()
            
        # 4. Prepare data for ML model
        input_features = pd.DataFrame([{
            'institute_name': college_name,
            'inst_type': row['inst_type'],
            'branch_name': branch_name,
            'year': 2026, 
            'round_number': target_round, 
            'quota': actual_quota,
            'category': data.get('category'),
            'gender': data.get('gender'),
            'change_recent': change_recent,
            'change_older': change_older,
            'avg_rank': avg_rank,
            'trend': trend
        }])
        
        try:
            for col in input_features.columns:
                if col in encoders:
                    le = encoders[col]
                    input_features[col] = input_features[col].apply(
                        lambda x: le.transform([str(x)])[0] if str(x) in le.classes_ else 0
                    )
        except Exception:
            continue
        
        if is_iit:
            if not jee_adv_rank:
                continue
            effective_rank = jee_adv_rank
        else:
            effective_rank = jee_main_rank

        # 5. Make Predictions using Intrinsic Ensemble Variance
        expected_cols = [
            'institute_name', 'inst_type', 'branch_name', 'year', 'round_number', 
            'quota', 'category', 'gender', 'change_recent', 'change_older', 
            'avg_rank', 'trend'
        ]
        input_features = input_features[expected_cols]
        
        # Get the mean prediction (the actual predicted cutoff)
        predicted_cutoff = int(cutoff_model.predict(input_features)[0])
        
        # Get predictions from all 100 individual trees to calculate variance
        # (We use .values to pass the raw numpy array, which is faster and avoids warnings)
        tree_predictions = np.array([
            tree.predict(input_features.values)[0] 
            for tree in cutoff_model.estimators_
        ])        
        std_dev = tree_predictions.std()
        
        # --- FIX 2: REAL-WORLD VARIANCE ---
        # A college cutoff swings by at least 5% (or 50 ranks minimum) year-over-year. 
        # We force the Bell Curve to be wide enough to reflect real JoSAA volatility.
        realistic_std_dev = max(std_dev, predicted_cutoff * 0.05, 50.0)
        
        z_score = (effective_rank - predicted_cutoff) / realistic_std_dev
        
        probability = round(norm.sf(z_score) * 100, 1)
        
        # UX formatting: Nothing is ever truly 100% guaranteed or 0% impossible in JoSAA
        if probability >= 99.0:
            probability = 99.0
        elif probability <= 1.0:
            probability = 0.0

        if probability >= 75: status = "Safe 🟢"
        elif probability >= 40: status = "Borderline 🟡"
        else: status = "Reach 🔴"
        history_ranks = history_df['closing_rank'].tolist()
        history_ranks.reverse()
        notes = ""
        if len(history_ranks) <2 :
            notes = "Insufficient Data (New Branch)"
            trend_data = None
        else:
            trend_data = history_ranks

        choice_data = {
            "Institute": college_name,
            "Branch": branch_name,
            "Category": data.get('category'),
            "Quota": actual_quota,
            "Predicted Cutoff": predicted_cutoff,
            "Probability": probability,
            "Status": status,
            "Trend": trend_data, 
            "Notes": notes
        }
        results.append(choice_data)

    if not results:
        return jsonify({"error": "No match found. Try expanding your states or branches!"}),404
    results.sort(key=lambda x: x['Probability'])
    return jsonify(results)


# --- ADMIN ENDPOINTS ---

@app.route('/admin/institutes', methods=['GET'])
def get_institutes():
    """Admin endpoint to fetch all colleges and their status."""
    query = "SELECT id, name, inst_type, campus_status FROM institutes ORDER BY name"
    df = pd.read_sql(query, engine)
    return jsonify(df.to_dict(orient='records'))

@app.route('/admin/update-campus', methods=['POST'])
def update_campus():
    """Admin endpoint to save changes to the database."""
    req_data = request.json
    inst_id = req_data.get('id')
    new_status = req_data.get('campus_status')
    
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE institutes SET campus_status = :status WHERE id = :id"), 
            {"status": new_status, "id": inst_id}
        )
    return jsonify({"message": "Database successfully updated!"})

@app.route('/evaluate-upgrade', methods = ['POST'])
def evaluate_upgrade():
    data = request.json
    jee_main_rank = data.get('jee_main_rank')
    jee_adv_rank = data.get('jee_adv_rank')
    current_college = data.get('current_college')
    current_branch = data.get('current_branch')
    target_college = data.get('target_college')
    target_branch = data.get('target_branch')
    home_state = data.get('home_state')
    if current_college == target_college and current_branch == target_branch:
        return jsonify({"error": "You are already allotted this exact seat! You cannot upgrade to a seat you currently hold."}), 400
    state_query = text("SELECT state FROM institutes WHERE name = :college LIMIT 1")
    target_state_df = pd.read_sql(state_query, engine, params={"college": target_college})
    target_state = target_state_df['state'].iloc[0] if not target_state_df.empty else ""
    is_iit = "INDIAN INSTITUTE OF TECHNOLOGY" in target_college
    is_iiit = "INFORMATION TECHNOLOGY" in target_college
    if is_iit or is_iiit:
        actual_quota = "AI"
    else:
        actual_quota = "HS" if target_state == home_state else "OS"

    history_query = text("""
        SELECT year, closing_rank 
        FROM cutoffs c
        JOIN institutes i ON c.institute_id = i.id
        JOIN branches b ON c.branch_id = b.id
        WHERE i.name = :college AND b.full_name = :branch
          AND c.category = :category AND c.quota = :quota AND c.gender = :gender
          AND c.round_number = 6 
        ORDER BY year DESC LIMIT 3
    """)
    history_df = pd.read_sql(history_query, engine, params = {"college":target_college,"branch": target_branch,"category": data.get('category'), "quota": actual_quota, "gender": data.get('gender')})

    if(len(history_df) == 0):
        return jsonify({"error": "No historical data for this branch in Round 6."}), 400
    
    #2. Calculate Momentum
    avg_rank = history_df['closing_rank'].mean()
    change_recent = history_df['closing_rank'].iloc[0]- history_df['closing_rank'].iloc[1] if len(history_df) > 1 else 0
    change_older = history_df['closing_rank'].iloc[1]- history_df['closing_rank'].iloc[2] if len(history_df) > 2 else 0
    trend = change_recent - change_older

    #3. Build AI input
    inst_type = "IIT" if "INDIAN INSTITUTE OF TECHNOLOGY" in target_college else "NIT" if "NATIONAL INSTITUTE OF TECHNOLOGY" in target_college else "IIIT" if "INFORMATION TECHNOLOGY" in target_college else "GFTI"

    input_features = pd.DataFrame([{
        'institute_name':target_college, 'inst_type': inst_type, 'branch_name': target_branch,
        'year': 2026, 'round_number': 6, 'quota': actual_quota,
        'category': data.get('category'), 'gender': data.get('gender'),
        'change_recent': change_recent, 'change_older': change_older,
        'avg_rank': avg_rank, 'trend': trend
    }])
    
    for col in input_features.columns:
        if col in encoders:
            le = encoders[col]
            input_features[col] = input_features[col].apply(lambda x: le.transform([str(x)])[0] if str(x) in le.classes_ else 0)

    is_iit = 'INDIAN INSTITUTE OF TECHNOLOGY' in target_college
    if is_iit:
        if not jee_adv_rank:
            return jsonify({
                    "target_cutoff": 0,
                    "probability": 0.0,
                    "action": "Freeze",
                    "reason": "You cannot upgrade to an IIT without a valid JEE Advanced rank."
            })
        effective_rank = jee_adv_rank
    else:
        effective_rank = jee_main_rank
    #4. Probability Math
    expected_cols = ['institute_name', 'inst_type', 'branch_name', 'year', 'round_number', 'quota', 'category', 'gender', 'change_recent', 'change_older', 'avg_rank', 'trend']
    input_features = input_features[expected_cols]
    predicted_cutoff = int(cutoff_model.predict(input_features)[0])
    tree_predictions = np.array([tree.predict(input_features.values)[0] for tree in cutoff_model.estimators_])
    realistic_std_dev = max(tree_predictions.std(), predicted_cutoff*0.05, 50.0)
    z_score = (effective_rank - predicted_cutoff)/realistic_std_dev
    probability = round(norm.sf(z_score)* 100, 1)
    if probability >= 99.0: probability = 99.0
    elif probability <= 1.0: probability = 0.0

    if probability < 5.0:
        action = "Freeze"
        reason = "Mathematical odds of upgrade are near zero. Secure your current seat."
    elif current_college == target_college:
        action = "Slide"
        reason = f"You have a {probability}% chance of getting this better branch within the same campus."
    else:
        action = "Float"
        reason = f"You have a {probability}% chance of upgrading to this new campus. Float your seat!"
    
    return jsonify({
        "target_cutoff": predicted_cutoff,
        "probability": probability,
        "action": action,
        "reason": reason
    })

if __name__ == '__main__':
    # Debug is explicitly set to False to prevent the Windows restart loop crash
    app.run(debug=False, port=5000)