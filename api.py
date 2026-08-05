from flask import Flask, request, jsonify
import pandas as pd
from sqlalchemy import create_engine, text
from scipy.stats import norm
import os
from dotenv import load_dotenv
import statistics

from app import app

# ==========================================
# DATABASE CONNECTION
# ==========================================
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")

engine = create_engine(DATABASE_URL)

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def get_tier(institute):
    institute = institute.strip().upper()
    top_nits = ["TIRUCHIRAPPALLI", "SURATHKAL", "WARANGAL", "CALICUT",
                "ROURKELA", "ALLAHABAD", "NAGPUR", "KURUKSHETRA"]
    top_iiiits = ["HYDERABAD", "BANGALORE", "DELHI", "ALLAHABAD"]

    if "INDIAN INSTITUTE OF TECHNOLOGY" in institute and "IIIT" not in institute:
        return "IIT"
    elif any(t in institute for t in top_nits) and "NATIONAL INSTITUTE OF TECHNOLOGY" in institute:
        return "NIT_top"
    elif any(t in institute for t in top_iiiits) and "INFORMATION TECHNOLOGY" in institute:
        return "IIIT_top"
    elif "NATIONAL INSTITUTE OF TECHNOLOGY" in institute:
        return "NIT_other"
    elif "INFORMATION TECHNOLOGY" in institute:
        return "IIIT_other"
    else:
        return "GFTI"


def get_branch_score(branch):
    branch = branch.upper()
    if "COMPUTER SCIENCE" in branch or "ARTIFICIAL" in branch or "DATA" in branch:
        return 20
    elif "ELECTRONICS" in branch or "ECE" in branch or "ELECTRICAL" in branch:
        return 17
    elif "MECHANICAL" in branch or "AEROSPACE" in branch:
        return 11
    elif "CIVIL" in branch or "CHEMICAL" in branch:
        return 8
    else:
        return 5


def calculate_probability(effective_rank, history_ranks):
    """Calculate win probability using z-score normalization."""
    predicted_cutoff = sum(history_ranks) / len(history_ranks)
    std_dev = statistics.stdev(history_ranks) if len(history_ranks) > 1 else 0
    realistic_std_dev = max(std_dev, predicted_cutoff * 0.05, 50.0)
    z_score = (effective_rank - predicted_cutoff) / realistic_std_dev
    probability = round(norm.sf(z_score) * 100, 1)
    if probability >= 99.0:
        probability = 99.0
    elif probability <= 1.0:
        probability = 0.0
    return probability, int(predicted_cutoff)


def get_effective_rank(college_name, jee_main_rank, jee_adv_rank):
    """Route to correct rank based on institute type."""
    is_iit = "INDIAN INSTITUTE OF TECHNOLOGY" in college_name.upper()
    if is_iit:
        return jee_adv_rank, True
    return jee_main_rank, False


def get_actual_quota(college_name, college_state, home_state):
    """Return correct quota based on institute type and state matching."""
    college_upper = college_name.upper()
    is_iit = "INDIAN INSTITUTE OF TECHNOLOGY" in college_upper
    is_iiit = "INFORMATION TECHNOLOGY" in college_upper
    
    if is_iit or is_iiit:
        return "AI"
    return "HS" if college_state == home_state else "OS"


# ==========================================
# ROUTE 1: CHOICE LIST BUILDER
# ==========================================
@app.route('/generate-list', methods=['POST'])
def generate_list():
    data = request.json
    jee_main_rank = data.get('jee_main_rank')
    jee_adv_rank = data.get('jee_adv_rank')
    home_state = data.get('home_state')
    category = data.get('category')
    gender = data.get('gender')
    target_round = data.get('round_number', 6)
    preferred_branches = data.get('preferred_branches', [])
    preferred_states = data.get('preferred_states', [])

    # Fetch all distinct institute-branch combinations
    base_query = """
        SELECT DISTINCT i.name as college_name, b.full_name as branch_name, i.state as college_state
        FROM cutoffs c
        JOIN institutes i ON c.institute_id = i.id
        JOIN branches b ON c.branch_id = b.id
        WHERE c.category = :category AND c.gender = :gender
    """
    combinations_df = pd.read_sql(
        text(base_query), engine,
        params={"category": category, "gender": gender}
    )

    results = []

    for _, row in combinations_df.iterrows():
        college_name = row['college_name']
        branch_name = row['branch_name']
        college_state = row.get('college_state', '')

        # Dual rank router
        effective_rank, is_iit = get_effective_rank(college_name, jee_main_rank, jee_adv_rank)

        # Skip IITs if no advanced rank provided
        if is_iit and not jee_adv_rank:
            continue

        # Skip if no effective rank
        if not effective_rank:
            continue

        actual_quota = get_actual_quota(college_name, college_state, home_state)

        # Fetch 3-year history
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

        history_df = pd.read_sql(history_query, engine, params={
            "college": college_name,
            "branch": branch_name,
            "category": category,
            "quota": actual_quota,
            "gender": gender,
            "round_num": target_round
        })

        if len(history_df) == 0:
            continue

        history_ranks = list(reversed(history_df['closing_rank'].tolist()))

        notes = ""
        trend_data = None
        if len(history_ranks) < 2:
            notes = "Insufficient data (New Branch)"
        else:
            trend_data = history_ranks

        # Probability calculation
        probability, predicted_cutoff = calculate_probability(effective_rank, history_ranks)

        # Skip impossible reaches — rank worse than cutoff by more than 30%
        if predicted_cutoff > 0 and effective_rank > predicted_cutoff * 1.3:
            continue

        # Status
        if probability >= 75:
            status = "Safe"
        elif probability >= 40:
            status = "Borderline"
        else:
            status = "Reach"

        is_preferred = branch_name in preferred_branches

        results.append({
            "Institute": college_name,
            "Branch": branch_name,
            "Category": category,
            "Quota": actual_quota,
            "Predicted Cutoff": predicted_cutoff,
            "Probability": probability,
            "Status": status,
            "Trend": trend_data,
            "Notes": notes,
            "Is Preferred": is_preferred,
        })

    if not results:
        return jsonify({"error": "No matches found. Try expanding your search parameters!"}), 404

    # ── SCORING ENGINE ──────────────────────────────────────────────────────
    tier_scores = {
        "IIT": 100,
        "NIT_top": 80,
        "IIIT_top": 75,
        "NIT_other": 60,
        "IIIT_other": 55,
        "GFTI": 40
    }

    # Tier order for sorting: Reach first, Borderline middle, Safe last
    tier_order = {"Reach": 0, "Borderline": 1, "Safe": 2}

    for choice in results:
        tier_score = tier_scores.get(get_tier(choice['Institute']), 40)
        branch_score = get_branch_score(choice['Branch'])
        preferred_bonus = 500 if choice['Is Preferred'] else 0

        # Within-tier score: institute quality + branch + probability as tiebreaker
        within_tier_score = (
            tier_score * 2 +          # Institute quality — dominant factor
            branch_score * 3 +        # Branch preference — strong factor
            choice['Probability'] +   # Probability — tiebreaker
            preferred_bonus           # Preferred branch — massive boost
        )

        choice['tier_rank'] = tier_order.get(choice['Status'], 1)
        choice['Score'] = within_tier_score

    # Sort: tier first (Reach → Borderline → Safe), then within-tier score descending
    results.sort(key=lambda x: (x['tier_rank'], -x['Score']))

    # Add choice number
    for i, choice in enumerate(results):
        choice['Choice #'] = i + 1
        # Clean up internal fields before sending
        del choice['tier_rank']

    return jsonify(results)


# ==========================================
# ROUTE 2: LIVE ROUND TRACKER
# ==========================================
@app.route('/evaluate-upgrade', methods=['POST'])
def evaluate_upgrade():
    data = request.json
    jee_main_rank = data.get('jee_main_rank')
    jee_adv_rank = data.get('jee_adv_rank')
    home_state = data.get('home_state')
    category = data.get('category')
    gender = data.get('gender')

    current_college = data.get('current_college')
    current_branch = data.get('current_branch')
    target_college = data.get('target_college')
    target_branch = data.get('target_branch')

    if current_college == target_college and current_branch == target_branch:
        return jsonify({
            "error": "You are already allotted this exact seat! You cannot upgrade to a seat you currently hold."
        }), 400

    # Dual rank router
    effective_rank, is_iit = get_effective_rank(target_college, jee_main_rank, jee_adv_rank)

    if is_iit and not jee_adv_rank:
        return jsonify({
            "target_cutoff": "N/A",
            "probability": 0.0,
            "action": "FREEZE",
            "reason": "You cannot upgrade to an IIT without a valid JEE Advanced rank."
        })

    if not effective_rank:
        return jsonify({"error": "No valid rank provided."}), 400

    state_query = text("SELECT state FROM institutes WHERE name = :college LIMIT 1")
    target_state_df = pd.read_sql(state_query, engine, params={"college": target_college})
    target_state = target_state_df['state'].iloc[0] if not target_state_df.empty else ""

    actual_quota = get_actual_quota(target_college, target_state, home_state)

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
          AND c.round_number = 6
        ORDER BY year DESC
        LIMIT 3
    """)

    history_df = pd.read_sql(history_query, engine, params={
        "college": target_college,
        "branch": target_branch,
        "category": category,
        "quota": actual_quota,
        "gender": gender
    })

    if len(history_df) == 0:
        return jsonify({
            "error": f"No historical Round 6 cutoff data found for {target_branch} at {target_college} ({actual_quota} Quota)."
        }), 404

    history_ranks = history_df['closing_rank'].tolist()
    probability, predicted_cutoff = calculate_probability(effective_rank, history_ranks)

    if probability >= 75:
        action = "FLOAT or SLIDE"
        reason = "Mathematical certainty is very high. Do not freeze — let the system upgrade you automatically."
    elif probability >= 30:
        action = "FLOAT"
        reason = "You have a real statistical chance of winning this seat. Floating is mathematically recommended."
    else:
        action = "FREEZE"
        reason = "Your probability of upgrading to this seat is essentially zero. Freeze if you are satisfied with your current allotment to avoid any administrative risk."

    return jsonify({
        "target_cutoff": predicted_cutoff,
        "probability": probability,
        "action": action,
        "reason": reason
    })


if __name__ == '__main__':
    app.run(debug=True)