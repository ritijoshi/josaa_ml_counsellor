import pandas as pd
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error
import joblib
import os
from dotenv import load_dotenv

load_dotenv()
db_password = os.getenv("DB_PASSWORD")

print('Fetching data from databases')
db_uri = f'postgresql://postgres:{db_password}@localhost/josaa_predictor'
engine = create_engine(db_uri)

query = """
    SELECT
        i.name as institute_name,
        i.inst_type,
        b.full_name as branch_name,
        c.year,
        c.round_number,
        c.quota,
        c.category,
        c.gender,
        c.closing_rank
        from cutoffs c
        join institutes i on c.institute_id = i.id
        join branches b on c.branch_id = b.id
"""

df = pd.read_sql(query, engine)
print(f"Loaded {len(df)} records. Beginning feature engineering...")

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
print(f"Data engineered. {len(df)} records remaining for training. Encoding text...")


encoders = {}
text_columns = df.select_dtypes(include = ['object']).columns
print(f"Found text columns to encode: {list(text_columns)}")
for col in text_columns:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col].astype(str))
    encoders[col] = le

joblib.dump(encoders, 'encoders.pkl')
X = df.drop(columns = ['closing_rank'])
y = df['closing_rank']
X_train, X_test, y_train, y_test = train_test_split(X,y, test_size = 0.2, random_state=42)
print("Training the Random Forest model (this might take a minute)...")
model = RandomForestRegressor(n_estimators = 100, random_state = 42)
model.fit(X_train,y_train)
print('Evalluating Model...')
predictions = model.predict(X_test)
mae = mean_absolute_error(y_test, predictions)
print(f"Model Mean Absolute Error: +/- {mae:.2f} ranks")
joblib.dump(model, 'cutoff_predictor.pkl')
print("Model saved successfully as 'cutoff_predictor.pkl'!")