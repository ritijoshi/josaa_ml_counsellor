from flask import Flask, request, jsonify
import pandas as pd
import joblib
from sqlalchemy import create_engine, text
from constants import CITY_TO_STATE
import numpy as np
from scipy.stats import norm
import os
from dotenv import load_dotenv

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
db_uri = 'postgresql://postgres:{db_password}@localhost/josaa_predictor'
engine = create_engine(db_uri)

@app.route('/generate-list', methods=['POST'])
def generate_list():
    data = request.json
    user_rank = data.get('student_rank')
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
            "quota": data.get('quota'),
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
            'quota': data.get('quota'),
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
        
        z_score = (user_rank - predicted_cutoff) / realistic_std_dev
        
        probability = round(norm.sf(z_score) * 100, 1)
        
        # UX formatting: Nothing is ever truly 100% guaranteed or 0% impossible in JoSAA
        if probability >= 99.0:
            probability = 99.0
        elif probability <= 1.0:
            probability = 0.0
            
        results.append({
            "institute_name": college_name,
            "branch_name": branch_name,
            "state": college_state,
            "campus_status": campus_status,
            "predicted_cutoff": predicted_cutoff,
            "probability": probability,
            "trend": float(trend),
            "seat_type": f"{data.get('category')} - {data.get('quota')}"
        })
        
    # 6. Sort STRICTLY by prestige (lowest predicted cutoff)
    results = sorted(results, key=lambda x: x['predicted_cutoff'])
    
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

if __name__ == '__main__':
    # Debug is explicitly set to False to prevent the Windows restart loop crash
    app.run(debug=False, port=5000)