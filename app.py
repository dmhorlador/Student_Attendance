from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from datetime import datetime, date
import qrcode
import os
import json
import hashlib
import base64
from io import BytesIO

app = Flask(__name__)
app.secret_key = 'attendance_secret_key_2024'

# SQLite for portability (swap to MySQL in production)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@app.context_processor
def inject_now():
    return {'now': datetime.now(), 'now_date': date.today()}

# ─────────────────────────── MODELS ──────────────────────────────

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    def check_password(self, password):
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    course = db.Column(db.String(100), nullable=False)
    year_level = db.Column(db.String(20), nullable=False)
    qr_code_path = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    attendances = db.relationship('Attendance', backref='student', lazy=True)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255))
    attendances = db.relationship('Attendance', backref='subject', lazy=True)


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    date = db.Column(db.Date, default=date.today)
    time_in = db.Column(db.Time, default=datetime.utcnow().time)
    status = db.Column(db.String(20), default='Present')  # Present, Late, Absent


# ─────────────────────────── LOGIN ───────────────────────────────

@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        password = request.form.get('password')
        admin = Admin.query.first()
        if admin and admin.check_password(password):
            login_user(admin)
            return redirect(url_for('dashboard'))
        flash('Invalid password. Please try again.', 'danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─────────────────────────── DASHBOARD ───────────────────────────

@app.route('/')
@login_required
def dashboard():
    total_students = Student.query.count()
    total_subjects = Subject.query.count()
    today_count = Attendance.query.filter_by(date=date.today()).count()
    recent_attendance = (
        db.session.query(Attendance, Student, Subject)
        .join(Student, Attendance.student_id == Student.id)
        .join(Subject, Attendance.subject_id == Subject.id)
        .order_by(Attendance.id.desc())
        .limit(10)
        .all()
    )
    return render_template('dashboard.html',
                           total_students=total_students,
                           total_subjects=total_subjects,
                           today_count=today_count,
                           recent_attendance=recent_attendance)


# ─────────────────────────── STUDENTS ────────────────────────────

@app.route('/students')
@login_required
def students():
    all_students = Student.query.order_by(Student.name).all()
    return render_template('students.html', students=all_students)


@app.route('/students/add', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        student_id = request.form['student_id']
        name = request.form['name']
        email = request.form['email']
        course = request.form['course']
        year_level = request.form['year_level']

        if Student.query.filter_by(student_id=student_id).first():
            flash('Student ID already exists!', 'danger')
            return render_template('add_student.html')

        student = Student(student_id=student_id, name=name, email=email,
                          course=course, year_level=year_level)
        db.session.add(student)
        db.session.flush()  # get student.id before commit

        # Generate QR code
        qr_data = json.dumps({'id': student.id, 'student_id': student_id, 'name': name})
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color='black', back_color='white')
        filename = f'qr_{student_id}.png'
        path = os.path.join(app.root_path, 'static', 'qrcodes', filename)
        img.save(path)
        student.qr_code_path = f'qrcodes/{filename}'

        db.session.commit()
        flash(f'Student {name} added successfully!', 'success')
        return redirect(url_for('students'))
    return render_template('add_student.html')


@app.route('/students/edit/<int:student_id>', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    if request.method == 'POST':
        student.name = request.form['name']
        student.email = request.form['email']
        student.course = request.form['course']
        student.year_level = request.form['year_level']
        db.session.commit()
        flash('Student updated!', 'success')
        return redirect(url_for('students'))
    return render_template('edit_student.html', student=student)


@app.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    Attendance.query.filter_by(student_id=student.id).delete()
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted.', 'warning')
    return redirect(url_for('students'))


@app.route('/students/<int:student_id>/qr')
@login_required
def view_qr(student_id):
    student = Student.query.get_or_404(student_id)
    return render_template('view_qr.html', student=student)


# ─────────────────────────── SUBJECTS ────────────────────────────

@app.route('/subjects')
@login_required
def subjects():
    all_subjects = Subject.query.order_by(Subject.code).all()
    return render_template('subjects.html', subjects=all_subjects)


@app.route('/subjects/add', methods=['GET', 'POST'])
@login_required
def add_subject():
    if request.method == 'POST':
        code = request.form['code']
        name = request.form['name']
        description = request.form.get('description', '')
        if Subject.query.filter_by(code=code).first():
            flash('Subject code already exists!', 'danger')
            return render_template('add_subject.html')
        subject = Subject(code=code, name=name, description=description)
        db.session.add(subject)
        db.session.commit()
        flash(f'Subject {name} added!', 'success')
        return redirect(url_for('subjects'))
    return render_template('add_subject.html')


@app.route('/subjects/delete/<int:subject_id>', methods=['POST'])
@login_required
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    Attendance.query.filter_by(subject_id=subject.id).delete()
    db.session.delete(subject)
    db.session.commit()
    flash('Subject deleted.', 'warning')
    return redirect(url_for('subjects'))


# ─────────────────────────── SCAN QR ─────────────────────────────

@app.route('/scan')
@login_required
def scan():
    subjects = Subject.query.order_by(Subject.code).all()
    return render_template('scan.html', subjects=subjects)


@app.route('/api/mark_attendance', methods=['POST'])
@login_required
def mark_attendance():
    data = request.get_json()
    qr_data_str = data.get('qr_data')
    subject_id = data.get('subject_id')

    if not qr_data_str or not subject_id:
        return jsonify({'success': False, 'message': 'Missing QR data or subject.'})

    try:
        qr_info = json.loads(qr_data_str)
        student = Student.query.get(qr_info['id'])
        if not student:
            return jsonify({'success': False, 'message': 'Student not found.'})

        # Check duplicate today
        existing = Attendance.query.filter_by(
            student_id=student.id,
            subject_id=subject_id,
            date=date.today()
        ).first()

        if existing:
            return jsonify({
                'success': False,
                'message': f'{student.name} already marked for today!'
            })

        now = datetime.now()
        status = 'Late' if now.hour >= 8 and now.minute > 15 else 'Present'
        attendance = Attendance(
            student_id=student.id,
            subject_id=int(subject_id),
            date=date.today(),
            time_in=now.time(),
            status=status
        )
        db.session.add(attendance)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'✓ {student.name} marked as {status}!',
            'student': {
                'name': student.name,
                'student_id': student.student_id,
                'course': student.course,
                'status': status,
                'time': now.strftime('%I:%M %p')
            }
        })
    except (json.JSONDecodeError, KeyError):
        return jsonify({'success': False, 'message': 'Invalid QR code.'})


# ─────────────────────────── ATTENDANCE RECORDS ──────────────────

@app.route('/attendance')
@login_required
def attendance():
    subjects = Subject.query.all()
    selected_subject = request.args.get('subject_id', type=int)
    selected_date = request.args.get('date', date.today().isoformat())

    query = (
        db.session.query(Attendance, Student, Subject)
        .join(Student, Attendance.student_id == Student.id)
        .join(Subject, Attendance.subject_id == Subject.id)
    )

    if selected_subject:
        query = query.filter(Attendance.subject_id == selected_subject)
    if selected_date:
        query = query.filter(Attendance.date == selected_date)

    records = query.order_by(Attendance.time_in.desc()).all()
    return render_template('attendance.html',
                           records=records,
                           subjects=subjects,
                           selected_subject=selected_subject,
                           selected_date=selected_date)


@app.route('/attendance/delete/<int:att_id>', methods=['POST'])
@login_required
def delete_attendance(att_id):
    att = Attendance.query.get_or_404(att_id)
    db.session.delete(att)
    db.session.commit()
    flash('Attendance record deleted.', 'warning')
    return redirect(url_for('attendance'))


# ─────────────────────────── REPORTS ─────────────────────────────

@app.route('/reports')
@login_required
def reports():
    students = Student.query.all()
    subjects = Subject.query.all()
    selected_student = request.args.get('student_id', type=int)
    selected_subject = request.args.get('subject_id', type=int)

    summary = []
    if selected_student and selected_subject:
        records = Attendance.query.filter_by(
            student_id=selected_student,
            subject_id=selected_subject
        ).order_by(Attendance.date.desc()).all()
        present = sum(1 for r in records if r.status in ('Present', 'Late'))
        summary = {
            'records': records,
            'present': present,
            'total': len(records),
            'rate': round((present / len(records)) * 100, 1) if records else 0
        }

    return render_template('reports.html',
                           students=students,
                           subjects=subjects,
                           summary=summary,
                           selected_student=selected_student,
                           selected_subject=selected_subject)


# ─────────────────────────── INIT ────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()
        if not Admin.query.first():
            admin = Admin(
                username='admin',
                password_hash=hashlib.sha256('password'.encode()).hexdigest()
            )
            db.session.add(admin)
            db.session.commit()
            print('✓ Default admin created. Password: password')

        # Seed sample data
        if not Subject.query.first():
            subjects = [
                Subject(code='CS101', name='Introduction to Computing', description='Basics of computer science'),
                Subject(code='MATH201', name='Calculus I', description='Differential and integral calculus'),
                Subject(code='ENG101', name='English Communication', description='Academic writing and communication'),
            ]
            db.session.bulk_save_objects(subjects)
            db.session.commit()

        if not Student.query.first():
            sample_students = [
                ('2024-0001', 'Maria Santos', 'maria@school.edu', 'BSCS', '1st Year'),
                ('2024-0002', 'Juan Dela Cruz', 'juan@school.edu', 'BSIT', '2nd Year'),
                ('2024-0003', 'Ana Reyes', 'ana@school.edu', 'BSCS', '1st Year'),
            ]
            for sid, name, email, course, year in sample_students:
                s = Student(student_id=sid, name=name, email=email, course=course, year_level=year)
                db.session.add(s)
                db.session.flush()
                qr_data = json.dumps({'id': s.id, 'student_id': sid, 'name': name})
                qr = qrcode.QRCode(version=1, box_size=10, border=4)
                qr.add_data(qr_data)
                qr.make(fit=True)
                img = qr.make_image(fill_color='black', back_color='white')
                filename = f'qr_{sid}.png'
                path = os.path.join(app.root_path, 'static', 'qrcodes', filename)
                img.save(path)
                s.qr_code_path = f'qrcodes/{filename}'
            db.session.commit()
            print('✓ Sample students & subjects seeded.')


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
