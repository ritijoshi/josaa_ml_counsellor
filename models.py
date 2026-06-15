from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Institute(db.Model):
    __tablename__ = 'institutes'
    id = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(255), unique = True, nullable = False)

    inst_type = db.Column(db.String(50), nullable = False)
    location = db.Column(db.String(100), nullable = False)

class Branch(db.Model):
    __tablename__ = 'branches'
    id = db.Column(db.Integer, primary_key = True)
    full_name = db.Column(db.Text, unique = True, nullable = False)

class Cutoff(db.Model):
    __tablename__ = 'cutoffs'

    id = db.Column(db.Integer, primary_key = True)
    institute_id = db.Column(db.Integer, db.ForeignKey('institutes.id'), nullable = False)
    branch_id = db.Column(db.Integer, db.ForeignKey('branches.id'), nullable = False)
    year = db.Column(db.Integer, nullable = False)
    round_number = db.Column(db.Integer, nullable = False)
    quota = db.Column(db.String(10), nullable = False)
    category = db.Column(db.String(50), nullable = False)
    gender = db.Column(db.String(50), nullable = False)
    opening_rank = db.Column(db.Integer, nullable = False)
    closing_rank = db.Column(db.Integer, nullable = False)

    institute = db.relationship('Institute', backref='cutoffs')
    branch = db.relationship('Branch', backref='cutoffs')