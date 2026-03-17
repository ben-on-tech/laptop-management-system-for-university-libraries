import os

class Config:
    SQLALCHEMY_DATABASE_URI = "postgresql://postgres:yourpassword%4021@localhost:5432/student_laptop_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
