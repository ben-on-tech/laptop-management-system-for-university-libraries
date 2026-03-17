from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), nullable=False)
    student_photo = db.Column(db.String(255))
    laptop_serial = db.Column(db.String(50), nullable=False)
    pc_model = db.Column(db.String(50))
    laptop_photo = db.Column(db.String(255))
    unique_barcode = db.Column(db.String(50), unique=True, nullable=False)
    status = db.Column(db.String(20), default='normal')  # normal or stolen
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin or security
