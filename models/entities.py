from datetime import date, datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db

class Admin(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    students = db.relationship('Student', back_populates='department', passive_deletes=True)
    courses = db.relationship('Course', back_populates='department', passive_deletes=True)

class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False)
    duration = db.Column(db.String(40), default='4 years')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'))
    department = db.relationship('Department', back_populates='courses')
    students = db.relationship('Student', back_populates='course', passive_deletes=True)

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(20))
    email = db.Column(db.String(140), unique=True, nullable=False)
    phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    year = db.Column(db.Integer, default=1)
    admission_date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default='Active')
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'))
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='SET NULL'))
    department = db.relationship('Department', back_populates='students')
    course = db.relationship('Course', back_populates='students')
    marks = db.relationship('Mark', back_populates='student', cascade='all, delete-orphan')
    attendance = db.relationship('Attendance', back_populates='student', cascade='all, delete-orphan')

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False)
    semester = db.Column(db.Integer, nullable=False, default=1)
    marks = db.relationship('Mark', back_populates='subject', cascade='all, delete-orphan')

class Mark(db.Model):
    __tablename__ = 'marks'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', ondelete='CASCADE'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    academic_year = db.Column(db.String(20), default='2025-26')
    student = db.relationship('Student', back_populates='marks')
    subject = db.relationship('Subject', back_populates='marks')
    @property
    def grade(self):
        return 'A+' if self.score >= 90 else 'A' if self.score >= 80 else 'B' if self.score >= 70 else 'C' if self.score >= 60 else 'D' if self.score >= 50 else 'F'

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', ondelete='CASCADE'), nullable=False)
    attended = db.Column(db.Integer, default=0)
    total_classes = db.Column(db.Integer, default=0)
    month = db.Column(db.String(20), default='Current')
    student = db.relationship('Student', back_populates='attendance')
    subject = db.relationship('Subject')
    @property
    def percentage(self): return round((self.attended / self.total_classes) * 100, 1) if self.total_classes else 0
