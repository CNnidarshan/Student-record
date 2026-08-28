# CampusOS Student Record Management System

A full-stack Flask + SQLAlchemy student administration app with a responsive Bootstrap-inspired interface, secure hashed admin login, CRUD student workflows, catalog management, reports, and REST APIs for students, marks, and attendance.

## Windows setup

1. Install Python 3.11+ and MySQL 8+.
2. Open PowerShell in this folder and create an environment: `py -m venv .venv` then `.venv\\Scripts\\Activate.ps1`.
3. Install packages: `pip install -r requirements.txt`.
4. Create the database: `mysql -u root -p < schema.sql`.
5. For MySQL, set the connection string: `$env:DATABASE_URL = 'mysql+pymysql://root:YOUR_PASSWORD@localhost/student_management'`.
6. Set a real secret: `$env:SECRET_KEY = 'replace-with-a-long-random-value'`.
7. Start the server: `python app.py`, then open http://127.0.0.1:5000.

Without `DATABASE_URL`, the app uses a local SQLite file, which is useful for a quick demo. Tables and three sample students are created automatically on first start.

## Demo login

Username: `admin`  
Password: `admin123`

Change this credential before deploying.

## Structure

- `app.py`: application factory, web routes, authentication, seed data, and REST endpoints.
- `config.py`: environment-based secret and database configuration.
- `models/`: SQLAlchemy database object and relational entities.
- `templates/`: login, dashboard, student directory, profiles, catalog, and report views.
- `static/`: responsive CSS and small client-side behaviors.
- `schema.sql`: MySQL database creation command.

## API

Authenticated JSON endpoints include `POST /api/login`, `GET|POST /api/students`, `GET|PUT|DELETE /api/students/<id>`, `GET|POST /api/marks`, and `GET|POST /api/attendance`.
