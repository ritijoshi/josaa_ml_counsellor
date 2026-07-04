from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()
db_password = os.getenv("DB_PASSWORD", "").strip()
engine = create_engine(f'postgresql://postgres:{db_password}@127.0.0.1/josaa_predictor')

with engine.connect() as conn:
    # 1. Add the state column
    try:
        conn.execute(text("ALTER TABLE institutes ADD COLUMN state VARCHAR(100);"))
        conn.commit()
        print("Column 'state' added.")
    except Exception:
        print("Column 'state' already exists, moving to update.")
        conn.rollback()

    # 2. Map the states for all NITs
    nit_mapping = {
        "TIRUCHIRAPPALLI": "Tamil Nadu", "SURATHKAL": "Karnataka", "WARANGAL": "Telangana",
        "CALICUT": "Kerala", "ROURKELA": "Odisha", "ALLAHABAD": "Uttar Pradesh",
        "NAGPUR": "Maharashtra", "KURUKSHETRA": "Haryana", "DURGAPUR": "West Bengal",
        "SILCHAR": "Assam", "JAIPUR": "Rajasthan", "JALANDHAR": "Punjab",
        "SURAT": "Gujarat", "MEGHALAYA": "Meghalaya", "BHOPAL": "Madhya Pradesh",
        "RAIPUR": "Chhattisgarh", "AGARTALA": "Tripura", "GOA": "Goa",
        "JAMSHEDPUR": "Jharkhand", "PATNA": "Bihar", "HAMIRPUR": "Himachal Pradesh",
        "PUDUCHERRY": "Puducherry", "MANIPUR": "Manipur", "ARUNACHAL PRADESH": "Arunachal Pradesh",
        "SRINAGAR": "Jammu and Kashmir", "DELHI": "Delhi", "MIZORAM": "Mizoram",
        "NAGALAND": "Nagaland", "SIKKIM": "Sikkim", "UTTARAKHAND": "Uttarakhand",
        "ANDHRA PRADESH": "Andhra Pradesh"
    }

    for keyword, state in nit_mapping.items():
        query = text("UPDATE institutes SET state = :state WHERE name LIKE :keyword")
        conn.execute(query, {"state": state, "keyword": f"%{keyword}%"})

    conn.commit()
    print("Database migration complete! NIT states have been successfully mapped.")