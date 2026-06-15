import pandas as pd
import glob
import os

print("Starting data merge process...")
file_pattern = "josaa_*_round_*.csv"
all_files = glob.glob(file_pattern)

if not all_files:
    print("no csv files found")
    exit()

dataframe_list = []

for file in all_files:
    df = pd.read_csv(file)
    filename = os.path.basename(file)
    name_parts = filename.split("_")
    year = name_parts[1]
    round_no = name_parts[3].replace(".csv","")
    df.insert(0, "Year", year)
    df.insert(1, "Round", round_no)
    dataframe_list.append(df)
    print(f"Processed: {year} Round {round_no} ({len(df)} rows)")

master_database = pd.concat(dataframe_list, ignore_index = True)
master_database.to_csv("josaa_master_database.csv", index = False)

print("\nsuccess!")
print(f"Master Database created with a total of {len(master_database)} rows.")