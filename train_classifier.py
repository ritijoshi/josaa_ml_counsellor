import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import joblib
import os
from dotenv import load_dotenv

load_dotenv()
db_password = os.getenv("DB_PASSWORD")

print("Step 1: Fetching historical data...")
db_uri = f'postgresql://postgres:{db_password}@localhost/josaa_predictor'
engine = create_engine(db_uri)
query = """
    SELECT 
        i.name AS institute_name, 
        i.inst_type,
        b.full_name AS branch_name, 
        c.year, 
        c.round_number, 
        c.quota, 
        c.category, 
        c.gender, 
        c.closing_rank
    FROM cutoffs c
    JOIN institutes i ON c.institute_id = i.id
    JOIN branches b ON c.branch_id = b.id
"""

df = pd.read_sql(query, engine)

# --- NEW: FEATURE ENGINEERING (Velocity & Momentum) ---
df = df.sort_values(by=['institute_name', 'branch_name', 'category', 'quota', 'gender', 'year'])
grouped = df.groupby(['institute_name', 'branch_name', 'category', 'quota', 'gender'])
df['closing_rank_prev_1'] = grouped['closing_rank'].shift(1)
df['closing_rank_prev_2'] = grouped['closing_rank'].shift(2)
df['change_recent'] = df['closing_rank'] - df['closing_rank_prev_1']
df['change_older'] = df['closing_rank_prev_1'] - df['closing_rank_prev_2']
df['avg_rank'] = df[['closing_rank', 'closing_rank_prev_1', 'closing_rank_prev_2']].mean(axis=1)
df['trend'] = df['change_recent'] - df['change_older']
df = df.dropna(subset=['trend'])
df = df.drop(columns=['closing_rank_prev_1', 'closing_rank_prev_2'])

# ---> PASTE YOUR DIAGNOSTIC CHECKS HERE <---
print("\n--- DATA HEALTH CHECK ---")
print("Missing Values (NaNs):")
print(df[['change_recent', 'change_older', 'avg_rank', 'trend']].isnull().sum())
print("\nZero Values (Flatlined Cutoffs):")
print(df[['change_recent', 'change_older', 'avg_rank', 'trend']].eq(0).sum())
print("-------------------------\n")
# ---> PASTE YOUR EXTRA INSPECTION HERE <---
print("\n--- INSPECTING FLATLINE RECORDS (CHANGE_RECENT == 0) ---")
# Adjusting the column names to match the exact variables in this script's scope
zero_change = df[df['change_recent'] == 0][[
    'institute_name', 
    'branch_name', 
    'category', 
    'round_number', 
    'closing_rank', # Current year prediction baseline (e.g., 2024/2025)
    'change_recent'
]].head(20)

print(zero_change.to_string())
print("-------------------------------------------------------\n")


print("Step 2: Generating Synthetic Student Applications...")
synthetic_data = []

for _,row in df.iterrows():
    real_cutoff = row['closing_rank']
    base_features = {
        'institute_name': row['institute_name'],
        'inst_type': row['inst_type'],
        'branch_name': row['branch_name'],
        'year': row['year'],
        'round_number': row['round_number'],
        'quota': row['quota'],
        'category': row['category'],
        'gender': row['gender'],
        'change_recent': row['change_recent'],
        'change_older': row['change_older'],
        'avg_rank': row['avg_rank'],
        'trend': row['trend']
    }

    safe_rank = int(real_cutoff * np.random.uniform(0.5,0.8))
    synthetic_data.append({**base_features, 'student_rank': safe_rank, 'is_admitted': 1})
    border_in_rank = int(real_cutoff * np.random.uniform(0.85,0.99))
    synthetic_data.append({**base_features, 'student_rank':border_in_rank, 'is_admitted':1})
    border_out_rank = int(real_cutoff * np.random.uniform(1.01,1.15))
    synthetic_data.append({**base_features, 'student_rank':border_out_rank, 'is_admitted':0})
    unsafe_rank = int(real_cutoff * np.random.uniform(1.2,2))
    synthetic_data.append({**base_features, 'student_rank':unsafe_rank, 'is_admitted':0})

sim_df = pd.DataFrame(synthetic_data)
print(f"Generated {len(sim_df)} simulated applications.")
print("Step 3: Encoding text data using existing encoders...")
encoders = joblib.load('encoders.pkl')
text_columns = sim_df.select_dtypes(include = 'object').columns
for col in text_columns:
    le = encoders[col]
    sim_df[col] = le.transform(sim_df[col].astype(str))

print("Step 4: Training the Random Forest Classifier...")
X = sim_df.drop(columns=['is_admitted'])
y = sim_df['is_admitted']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# We use fewer estimators here to keep the file size and prediction speed fast
classifier = RandomForestClassifier(n_estimators=50, max_depth=15, random_state=42)
classifier.fit(X_train, y_train)

print("Step 5: Evaluating Model...")
predictions = classifier.predict(X_test)
accuracy = accuracy_score(y_test, predictions)
print(f"Classifier Accuracy: {accuracy * 100:.2f}%")


joblib.dump(classifier, 'seat_classifier.pkl')
print("Model saved successfully as 'seat_classifier.pkl'!")