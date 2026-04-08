# config.py — copy this and adjust for your environment
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change_me_in_production')
    # SQLite (default — no setup needed)
    SQLALCHEMY_DATABASE_URI = 'sqlite:///attendance.db'

class MySQLConfig(Config):
    # MySQL — install: pip install pymysql cryptography
    # Create DB first: CREATE DATABASE attendance_db CHARACTER SET utf8mb4;
    SQLALCHEMY_DATABASE_URI = (
        'mysql+pymysql://root:yourpassword@localhost:3306/attendance_db'
    )

# To switch to MySQL, edit app.py:
#   from config import MySQLConfig
#   app.config.from_object(MySQLConfig)
