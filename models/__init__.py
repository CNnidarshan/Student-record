from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .entities import Admin, Department, Course, Student, Subject, Mark, Attendance

__all__ = ['db', 'Admin', 'Department', 'Course', 'Student', 'Subject', 'Mark', 'Attendance']
