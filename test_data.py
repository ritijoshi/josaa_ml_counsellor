import pandas as pd
df = pd.read_csv('josaa_master_database.csv')

column_mapping = {
        "Institute" : "institute_name",
        "Academic Program Name" : "branch_name",
        "Quota" : "quota",
        "Seat Type" : "category",
        "Gender" : "gender",
        "Opening Rank" : "opening_rank",
        "Closing Rank" : "closing_rank",
        "Round" : "round_no",
        "Year" : "year"
    }

df = df.rename(columns = column_mapping)

# Find all rows where closing rank is 1
suspicious = df[df['closing_rank'] == 1]
print(suspicious[['institute_name', 'branch_name', 'category', 'round_no', 'closing_rank']].to_string())
print(f"\nTotal suspicious rows: {len(suspicious)}")