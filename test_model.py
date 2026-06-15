import pandas as pd
import joblib

print("Loading Models and Encoders...")
# Use joblib to match how they were saved in the training scripts
try:
    cutoff_model = joblib.load('cutoff_predictor.pkl')
    classifier_model = joblib.load('seat_classifier.pkl')
    encoders = joblib.load('encoders.pkl')
    print("Models loaded successfully!\n")
except Exception as e:
    print(f"Error loading models. Ensure you are in the correct directory. Details: {e}")
    exit()

# --- Test 1: Class Distribution ---
# Note: Because we generate your synthetic student applications on the fly in 
# train_classifier.py, there isn't a static CSV to load. If you want to check 
# class balance, you would print it directly inside your training script. 
# We will skip to the most important test: The Probability Curve.


# --- Test 2: Probability Curve for a Top-Tier Institute ---
print("--- TEST: Probability Curve for IIT Delhi (Computer Science) ---")

# 1. Define the exact base profile using human-readable strings
# Make sure these strings EXACTLY match the capitalization in your database
base_features = {
    'institute_name': 'INDIAN INSTITUTE OF TECHNOLOGY DELHI', 
    'inst_type': 'IIT',
    'branch_name': 'COMPUTER SCIENCE AND ENGINEERING (4 YEARS, BACHELOR OF TECHNOLOGY)',
    'year': 2026,
    'round_number': 6,
    'quota': 'AI',
    'category': 'OPEN',
    'gender': 'GENDER-NEUTRAL',
    
    # Dummy Momentum Data (Assuming IIT Delhi CSE is highly competitive and stable)
    'change_recent': 2,   # Dropped 2 ranks last year
    'change_older': -5,   # Gained 5 ranks the year before
    'avg_rank': 105,      # Averages around rank 105
    'trend': 7            # Trajectory is slightly loosening
}

# 2. Test a range of ranks from "Guaranteed" to "Impossible"
test_cases = [10, 50, 100, 150, 500, 1000]

for rank in test_cases:
    # Create a fresh DataFrame for this specific test case
    input_df = pd.DataFrame([base_features])

    # 3. Safely encode the text columns into integers
    for col in input_df.columns:
        if col in encoders:
            le = encoders[col]
            # If the string exists in the encoder, transform it. Otherwise, default to 0.
            input_df[col] = input_df[col].apply(
                lambda x: le.transform([str(x)])[0] if str(x) in le.classes_ else 0
            )

    # 4. Predict the Cutoff (Model 1)
    # The cutoff model expects features WITHOUT the student_rank
    expected_cutoff_cols = [
        'institute_name', 'inst_type', 'branch_name', 'year', 'round_number', 
        'quota', 'category', 'gender', 'change_recent', 'change_older', 
        'avg_rank', 'trend'
    ]
    cutoff_input = input_df[expected_cutoff_cols]
    predicted_cutoff = int(cutoff_model.predict(cutoff_input)[0])

    # 5. Predict the Probability (Model 2)
    # The classifier expects everything PLUS the student_rank
    classifier_input = cutoff_input.copy()
    classifier_input['student_rank'] = rank
    
    # Extract the probability of Class 1 (Admission Successful)
    prob = classifier_model.predict_proba(classifier_input)[0][1]

    # Print the formatted result
    print(f"Student Rank {rank:4d} | Predicted Cutoff: {predicted_cutoff} | Admission Probability: {prob*100:>5.1f}%")

