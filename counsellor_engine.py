import pandas as pd

print("Loading Counselling Engine data")
df = pd.read_csv("josaa_master_database.csv")
df.columns = df.columns.str.strip()

#student profile
user_rank = 15000
user_category = "OPEN"
user_gender = "Gender-Neutral"
reach_buffer = 3000
target_rank = user_rank - reach_buffer
dream_institutes = ["Indian Institute of Technology Bombay", "Indian Institute of Technology Delhi"]
preferred_branches = ["Computer Science","Artificial Intelligence", "Electronics", "Data Science"]
print(f"\nAnalyzing options for: {user_category} Category, {user_gender}, Rank {user_rank}...")
print(f"Targeting branches containing: {', '.join(preferred_branches)}")

df['Round'] = pd.to_numeric(df['Round'], errors = "coerce")
df['Closing Rank'] = pd.to_numeric(df['Closing Rank'], errors = 'coerce')
final_round_2024 = df[df['Year'] == 2024]['Round'].max()
final_round_2025 = df[df['Year'] == 2025]['Round'].maz()

base_data = df[
    (df["Seat Type"] == user_category) &
    (df["Gender"] == user_gender) &
    (df["Quota"].isin(["AI","OS"]))
].copy()



keyword_pattern = '|'.join(preferred_branches)
matches = matches[matches["Academic Program Name"].str.contains(keyword_pattern, case = False, na=False)]
matches = matches.sort_values(by = "Closing Rank", ascending = True)

final_display = matches[['Institute','Academic Program Name','Closing Rank']].head(20)

for index, row in enumerate(final_display.itertuples(), start = 1):
    print(f"Choice {index}: {row.Institute}")
    print(f"          Branch: {row._2}") # _2 refers to 'Academic Program Name'
    print(f"          Historical Cutoff: {row._3}")
    print("-" * 55)

if len(matches) == 0:
    print("No colleges match your strict branch preferences at this rank.")
