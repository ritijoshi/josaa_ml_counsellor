import pandas as pd
import numpy as np

def load_and_standardize(file_path):
    df = pd.read_csv(file_path)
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
    return df

def clean_rank_columns(df):
    for col in ["opening_rank","closing_rank"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace(",","")
            df[col] = df[col].str.extract(r"(\d+)")
            df[col] = pd.to_numeric(df[col], errors = 'coerce')
    df = df.dropna(subset = ["closing_rank"])
    df["closing_rank"] = df["closing_rank"].astype(int)
    return df

def standardize_text_fields(df):
    text_cols = ["institute_name","branch_name","gender","category"]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.upper()
    return df

def pipeline(file_path):
    print("Starting data cleaning pipeline")
    df = load_and_standardize(file_path)
    df = clean_rank_columns(df)
    df = standardize_text_fields(df)
    print("pipeline complete. Total cleaning rows : {len(df)}")
    return df

if __name__ == "__main__":
    clean_df = pipeline("josaa_master_database.csv")
    clean_df.to_csv("clean_cutoffs.csv", index=False)
    print("Saved clean data to 'clean_cutoffs.csv'")
