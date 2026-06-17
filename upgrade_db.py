# upgrade_db.py
import psycopg2
from constants import TRANSIT_CAMPUSES
import os
from dotenv import load_dotenv

load_dotenv()
db_password = os.getenv("DB_PASSWORD")

print("Connecting to database...")
# IMPORTANT: Use your actual password
conn = psycopg2.connect(
    dbname="josaa_predictor", 
    user="postgres", 
    password=f"{db_password}", 
    host="localhost"
)
conn.autocommit = True
cursor = conn.cursor()

try:
    # 1. Add the new column (defaulting everyone to Permanent)
    print("Adding campus_status column...")
    cursor.execute("ALTER TABLE institutes ADD COLUMN campus_status VARCHAR(50) DEFAULT 'Permanent';")
except psycopg2.errors.DuplicateColumn:
    print("Column already exists. Proceeding to backfill...")

# 2. Backfill the existing transit campuses so the DB is accurate out of the box
print("Backfilling transit campus data...")
for college in TRANSIT_CAMPUSES:
    cursor.execute(
        "UPDATE institutes SET campus_status = 'Transit/Construction' WHERE name = %s;", 
        (college,)
    )

print("Database upgraded successfully! You can delete this script now.")
cursor.close()
conn.close()