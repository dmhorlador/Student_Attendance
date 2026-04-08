# 📋 QR Code Student Attendance System

A full-stack web application for managing student attendance using QR codes, built with **Flask**, **MySQL/SQLite**, and **Bootstrap 5**.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔐 **Secure Login** | Password-protected admin panel |
| 👤 **Student Management** | Add, edit, delete students with auto QR generation |
| 📚 **Subject Management** | Manage multiple subjects/classes |
| 📷 **QR Code Scanner** | Real-time camera scanning via browser |
| ✅ **Smart Status** | Auto-detects Present vs. Late |
| 📊 **Attendance Records** | Filter by subject and date |
| 📈 **Reports** | Per-student attendance rate with progress tracking |
| 🖨️ **Print/Download QR** | Download student QR codes as PNG |

---

## 🚀 Quick Start

### 1. Clone / Download the project

```bash
git clone https://github.com/yourrepo/qr-attendance.git
cd qr-attendance
```

### 2. Create a virtual environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 🔑 Login

| Field | Value |
|---|---|
| Password | `password` |

> Change the password by modifying the hash in `init_db()` inside `app.py`.

---

## 🗄️ Database Configuration

### SQLite (Default — no setup needed)
The app uses SQLite out of the box. The database file `attendance.db` is created automatically on first run.

### MySQL (Production)
1. Install MySQL and create a database:
```sql
CREATE DATABASE attendance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. Edit `app.py`, replace the `SQLALCHEMY_DATABASE_URI` line:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = (
    'mysql+pymysql://root:yourpassword@localhost:3306/attendance_db'
)
```

3. Install MySQL driver (already in requirements):
```bash
pip install pymysql cryptography
```

---

## 📁 Project Structure

```
attendance_system/
├── app.py                  # Main Flask application
├── config.py               # Database config examples
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── static/
│   └── qrcodes/            # Generated QR code images
└── templates/
    ├── base.html           # Layout with sidebar
    ├── login.html          # Login page
    ├── dashboard.html      # Home dashboard
    ├── students.html       # Student list
    ├── add_student.html    # Add student form
    ├── edit_student.html   # Edit student form
    ├── view_qr.html        # QR code display
    ├── subjects.html       # Subject list
    ├── add_subject.html    # Add subject form
    ├── scan.html           # QR scanner page
    ├── attendance.html     # Attendance records
    └── reports.html        # Attendance reports
```

---

## 📖 How to Use

### Adding Students
1. Go to **Students → Add Student**
2. Fill in the student details
3. Click **Register Student** — a QR code is auto-generated

### Scanning Attendance
1. Go to **Scan QR**
2. Select the subject from the dropdown
3. Click **Start Camera**
4. Point the camera at a student's QR code
5. Attendance is marked automatically as **Present** or **Late**

> **Late** is determined if the scan happens after 8:15 AM. You can adjust this in `app.py` under `mark_attendance()`.

### Viewing Reports
1. Go to **Reports**
2. Select a student and a subject
3. Click **Generate** to see attendance rate and detailed history

### Printing QR Codes
1. Go to **Students**
2. Click **View QR** next to any student
3. Click **Download** or **Print**

---

## ⚙️ Configuration

### Change the Late Threshold
In `app.py`, find `mark_attendance()` and modify:
```python
status = 'Late' if now.hour >= 8 and now.minute > 15 else 'Present'
```

### Change Admin Password
In `app.py`, find `init_db()`:
```python
password_hash=hashlib.sha256('your_new_password'.encode()).hexdigest()
```

Or update the hash directly in the database.

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+, Flask 2.3, Flask-SQLAlchemy, Flask-Login
- **Frontend:** Bootstrap 5.3, Font Awesome 6, html5-qrcode
- **Database:** SQLite (default) / MySQL 8+ (production)
- **QR Generation:** `qrcode` + `Pillow`
- **QR Scanning:** `html5-qrcode` (browser-based, no install needed)

---

## 📝 Sample Data

On first run, the app seeds:
- **3 sample students** (Maria Santos, Juan Dela Cruz, Ana Reyes)
- **3 sample subjects** (CS101, MATH201, ENG101)

---

## 🔒 Security Notes

- Passwords are stored as SHA-256 hashes
- All routes require login via Flask-Login
- For production: use a strong `SECRET_KEY`, HTTPS, and a proper MySQL setup
- Consider switching to bcrypt for password hashing in production

---

## 📄 License

MIT License — free to use and modify for educational and personal projects.
