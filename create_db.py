import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from dotenv import load_dotenv

load_dotenv()
db_password = os.getenv("DB_PASSWORD")

print("Connecting to PostgreSQL...")

# We connect to the default 'postgres' database just to gain entry
connection = psycopg2.connect(
    dbname="postgres",
    user="postgres",
    password=f"{db_password}", # Put your password here
    host="localhost"
)

# This setting is required to run a CREATE DATABASE command in psycopg2
connection.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cursor = connection.cursor()

print("Creating josaa_predictor database...")
# Execute the SQL command to create the database
cursor.execute('CREATE DATABASE josaa_predictor;')

cursor.close()
connection.close()

print("Success! The database has been created.")