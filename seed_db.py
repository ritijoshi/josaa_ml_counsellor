import pandas as pd
from app import app
from models import db, Institute, Branch, Cutoff

def determine_inst_type(name):
    name_upper = name.upper()
    if 'INDIAN INSTITUTE OF TECHNOLOGY' in name_upper and 'INFORMATION' not in name_upper:
        return 'IIT'
    elif 'NATIONAL INSTITUTE OF TECHNOLOGY' in name_upper:
        return 'NIT'
    elif 'INDIAN INSTITUTE OF INFORMATION TECHNOLOGY' in name_upper:
        return 'IIIT'
    else:
        return 'GFTI'
    
def extract_location(name):
    """
    Attempts to extract the city or state from the college name.
    """
    # If there is a comma, the location is almost always everything after the last comma
    if ',' in name:
        return name.split(',')[-1].strip()
    
    # If no comma, the location is usually the last word (e.g., IIT BOMBAY)
    words = name.split()
    # Return the last word, and capitalize it nicely
    return words[-1].strip().title()
    
def seed_database():
    print("Loading clean csv...")
    df = pd.read_csv("clean_cutoffs.csv")
    with app.app_context():
        print("Resetting database tables...")
        db.drop_all()
        print("Creating database tables...")
        db.create_all()
        print("Seeding Institutes")
        unique_institutes = df["institute_name"].unique()
        inst_map = {}
        for inst_name in unique_institutes:
            inst_type = determine_inst_type(inst_name)
            inst_location = extract_location(inst_name)
            new_inst = Institute(name = inst_name, inst_type = inst_type, location = inst_location)
            db.session.add(new_inst)
            db.session.flush()
            inst_map[inst_name] = new_inst.id
        print("Seeding Branches")
        unique_branches = df['branch_name'].unique()
        branch_map = {}
        for branch_name in unique_branches:
            new_branch = Branch(full_name = branch_name)
            db.session.add(new_branch)
            db.session.flush()
            branch_map[branch_name] = new_branch.id

        db.session.commit()
        print('Seeding {len(df)} cutoffs.... (this might take a few seconds)')
        cutoffs_to_insert = []
        for index, row in df.iterrows():
            new_cutoff = Cutoff(
                institute_id=inst_map[row['institute_name']],
                branch_id=branch_map[row['branch_name']], # Adjust if your CSV column is different
                year=row['year'],
                round_number=row['round_no'],
                quota=row['quota'],
                category=row['category'],
                gender=row['gender'],
                opening_rank=row['opening_rank'],
                closing_rank=row['closing_rank']
            )
            cutoffs_to_insert.append(new_cutoff)

        db.session.bulk_save_objects(cutoffs_to_insert)
        db.session.commit()
        print("Database seeding complete!")

if __name__ == '__main__':
    seed_database()