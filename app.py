from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from sqlalchemy import or_, func
from config import Config
from models import db, Admin, Department, Course, Student, Subject, Mark, Attendance

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    with app.app_context():
        db.create_all()
        seed_data()

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if 'admin_id' not in session: return redirect(url_for('login'))
            return view(*args, **kwargs)
        return wrapped
    app.login_required = login_required

    @app.context_processor
    def inject_globals(): return {'current_admin': session.get('username'), 'today': date.today()}

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            admin = Admin.query.filter_by(username=request.form.get('username', '').strip()).first()
            if admin and admin.check_password(request.form.get('password', '')):
                session.clear(); session['admin_id'] = admin.id; session['username'] = admin.username
                return redirect(url_for('dashboard'))
            flash('Invalid username or password.', 'error')
        return render_template('login.html')

    @app.get('/logout')
    def logout(): session.clear(); return redirect(url_for('login'))

    @app.get('/')
    @login_required
    def dashboard():
        stats = {'students': Student.query.count(), 'courses': Course.query.count(), 'departments': Department.query.count(), 'active': Student.query.filter_by(status='Active').count()}
        recent = Student.query.order_by(Student.admission_date.desc(), Student.id.desc()).limit(5).all()
        return render_template('dashboard.html', stats=stats, recent=recent)

    @app.route('/students', methods=['GET', 'POST'])
    @login_required
    def students():
        if request.method == 'POST':
            form = request.form
            try:
                student = Student(student_id=form['student_id'].strip(), name=form['name'].strip(), email=form['email'].strip(), phone=form.get('phone'), address=form.get('address'), gender=form.get('gender'), year=int(form.get('year') or 1), department_id=int(form['department_id']) if form.get('department_id') else None, course_id=int(form['course_id']) if form.get('course_id') else None, date_of_birth=parse_date(form.get('date_of_birth')), admission_date=parse_date(form.get('admission_date')) or date.today())
                db.session.add(student); db.session.commit(); flash('Student added successfully.', 'success'); return redirect(url_for('students'))
            except Exception as exc: db.session.rollback(); flash('Could not save student. Check for duplicate ID or email.', 'error')
        query = request.args.get('q', '').strip(); department_id = request.args.get('department_id', type=int); year = request.args.get('year', type=int)
        statement = Student.query
        if query: statement = statement.filter(or_(Student.student_id.ilike(f'%{query}%'), Student.name.ilike(f'%{query}%'), Student.email.ilike(f'%{query}%')))
        if department_id: statement = statement.filter_by(department_id=department_id)
        if year: statement = statement.filter_by(year=year)
        return render_template('students.html', students=statement.order_by(Student.name).all(), departments=Department.query.order_by(Department.name).all(), courses=Course.query.order_by(Course.name).all(), filters={'q': query, 'department_id': department_id, 'year': year})

    @app.post('/students/<int:student_id>/delete')
    @login_required
    def delete_student(student_id):
        student = db.get_or_404(Student, student_id); db.session.delete(student); db.session.commit(); flash('Student removed.', 'success'); return redirect(url_for('students'))

    @app.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_student(student_id):
        student = db.get_or_404(Student, student_id)
        if request.method == 'POST':
            form = request.form
            student.name = form['name'].strip(); student.email = form['email'].strip(); student.phone = form.get('phone'); student.address = form.get('address')
            student.gender = form.get('gender'); student.year = int(form.get('year') or 1); student.department_id = int(form['department_id']) if form.get('department_id') else None; student.course_id = int(form['course_id']) if form.get('course_id') else None
            student.date_of_birth = parse_date(form.get('date_of_birth')); db.session.commit(); flash('Student details updated.', 'success'); return redirect(url_for('profile', student_id=student.id))
        return render_template('student_form.html', student=student, departments=Department.query.all(), courses=Course.query.all())

    @app.get('/students/<int:student_id>')
    @login_required
    def profile(student_id):
        return render_template('profile.html', student=db.get_or_404(Student, student_id))

    @app.get('/catalog/<kind>')
    @login_required
    def catalog(kind):
        if kind not in ('courses', 'departments'): return redirect(url_for('dashboard'))
        model = Course if kind == 'courses' else Department
        return render_template('catalog.html', kind=kind, records=model.query.order_by(model.name).all(), departments=Department.query.all())

    @app.post('/catalog/<kind>')
    @login_required
    def add_catalog(kind):
        form = request.form
        try:
            record = Course(name=form['name'], code=form['code'].upper(), duration=form.get('duration', '4 years'), department_id=int(form['department_id']) if form.get('department_id') else None) if kind == 'courses' else Department(name=form['name'], code=form['code'].upper())
            db.session.add(record); db.session.commit(); flash(f'{kind.title()[:-1]} added.', 'success')
        except Exception: db.session.rollback(); flash('Could not save. Code may already exist.', 'error')
        return redirect(url_for('catalog', kind=kind))

    @app.get('/reports')
    @login_required
    def reports(): return render_template('reports.html', students=Student.query.order_by(Student.name).all())

    @app.post('/api/login')
    def api_login():
        data = request.get_json(silent=True) or {}; admin = Admin.query.filter_by(username=data.get('username', '')).first()
        if not admin or not admin.check_password(data.get('password', '')): return jsonify(error='Invalid credentials'), 401
        session['admin_id'] = admin.id; session['username'] = admin.username; return jsonify(message='Logged in')

    @app.get('/api/students')
    @login_required
    def api_students(): return jsonify([student_json(s) for s in Student.query.order_by(Student.name).all()])

    @app.post('/api/students')
    @login_required
    def api_add_student():
        data = request.get_json() or {}; student = Student(student_id=data['student_id'], name=data['name'], email=data['email'], year=data.get('year', 1), department_id=data.get('department_id'), course_id=data.get('course_id'))
        db.session.add(student); db.session.commit(); return jsonify(student_json(student)), 201

    @app.route('/api/students/<int:student_id>', methods=['GET', 'PUT', 'DELETE'])
    @login_required
    def api_student(student_id):
        student = db.get_or_404(Student, student_id)
        if request.method == 'DELETE': db.session.delete(student); db.session.commit(); return jsonify(message='Deleted')
        if request.method == 'PUT':
            for field in ('name', 'email', 'phone', 'address', 'gender', 'year', 'department_id', 'course_id'):
                if field in (request.get_json() or {}): setattr(student, field, (request.get_json() or {})[field])
            db.session.commit()
        return jsonify(student_json(student))

    @app.get('/api/marks/<int:student_id>')
    @login_required
    def api_marks(student_id):
        return jsonify([{'id': mark.id, 'subject': mark.subject.name, 'code': mark.subject.code, 'score': mark.score, 'grade': mark.grade, 'academic_year': mark.academic_year} for mark in Mark.query.filter_by(student_id=student_id).all()])

    @app.post('/api/marks')
    @login_required
    def api_add_mark():
        data = request.get_json() or {}; mark = Mark(student_id=data['student_id'], subject_id=data['subject_id'], score=float(data['score']), academic_year=data.get('academic_year', '2025-26')); db.session.add(mark); db.session.commit(); return jsonify({'id': mark.id, 'grade': mark.grade}), 201

    @app.get('/api/attendance/<int:student_id>')
    @login_required
    def api_attendance(student_id):
        return jsonify([{'id': row.id, 'subject': row.subject.name, 'attended': row.attended, 'total_classes': row.total_classes, 'percentage': row.percentage, 'month': row.month} for row in Attendance.query.filter_by(student_id=student_id).all()])

    @app.post('/api/attendance')
    @login_required
    def api_add_attendance():
        data = request.get_json() or {}; row = Attendance(student_id=data['student_id'], subject_id=data['subject_id'], attended=int(data.get('attended', 0)), total_classes=int(data.get('total_classes', 0)), month=data.get('month', 'Current')); db.session.add(row); db.session.commit(); return jsonify({'id': row.id, 'percentage': row.percentage}), 201

    return app

def parse_date(value):
    try: return datetime.strptime(value, '%Y-%m-%d').date() if value else None
    except ValueError: return None

def student_json(student): return {'id': student.id, 'student_id': student.student_id, 'name': student.name, 'email': student.email, 'department': student.department.name if student.department else None, 'course': student.course.name if student.course else None, 'year': student.year, 'status': student.status}

def seed_data():
    if Admin.query.first(): return
    admin = Admin(username='admin'); admin.set_password('admin123'); db.session.add(admin)
    departments = [Department(name='Computer Science', code='CSE'), Department(name='Electronics', code='ECE'), Department(name='Mechanical Engineering', code='ME')]
    db.session.add_all(departments); db.session.flush()
    courses = [Course(name='B.Sc. Computer Science', code='BSCS', department_id=departments[0].id), Course(name='B.Tech Electronics', code='BTEC', department_id=departments[1].id), Course(name='B.Tech Mechanical', code='BTME', department_id=departments[2].id)]
    db.session.add_all(courses); db.session.flush()
    students = [Student(student_id='STU-2025-001', name='Aarav Mehta', email='aarav@example.com', department_id=departments[0].id, course_id=courses[0].id, year=2, gender='Male', phone='+91 98765 43210'), Student(student_id='STU-2025-002', name='Maya Shah', email='maya@example.com', department_id=departments[1].id, course_id=courses[1].id, year=1, gender='Female', phone='+91 98765 43211'), Student(student_id='STU-2024-014', name='Rohan Nair', email='rohan@example.com', department_id=departments[0].id, course_id=courses[0].id, year=3, gender='Male', phone='+91 98765 43212')]
    db.session.add_all(students); db.session.commit()

app = create_app()
if __name__ == '__main__': app.run(debug=True)
