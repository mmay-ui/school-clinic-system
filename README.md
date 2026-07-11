# School Clinic Management System

A beginner-friendly Django project based on the provided Product Requirements Document.

## What this build includes

- Role-based accounts: Clinic Nurse, Clinic Staff, Student
- Student health profiles, guardians, allergies, vaccinations, and medical history
- Consultation logging with vital signs and BMI calculation
- Medicine dispensing with inventory deduction and expired-stock protection
- Parent or guardian notification tracking
- Student record request approval workflow
- Inventory alerts and transaction history
- AI-style inventory forecasts for 7, 14, and 30 days
- Health trend analysis and outbreak signals
- PDF, Excel, and CSV report helpers
- Audit logging model for sensitive actions
- Responsive Bootstrap screens with Chart.js dashboards

## Step-by-step setup

1. Open a terminal in this folder.
2. Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Create the database tables:

```powershell
python manage.py makemigrations
python manage.py migrate
```

5. Add demo users and sample clinic data:

```powershell
python manage.py seed_demo
```

6. Start the app:

```powershell
python manage.py runserver
```

7. Visit `http://127.0.0.1:8000/`.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Clinic Nurse | nurse@example.com | DemoPass123! |
| Clinic Staff | staff@example.com | DemoPass123! |
| Student | student@example.com | DemoPass123! |

## How the project is organized

- `school_clinic_project/` contains Django settings and main URL routing.
- `clinic/models.py` defines the database tables from the PRD.
- `clinic/views.py` contains the page workflows.
- `clinic/services.py` contains forecasting, trend, inventory, BMI, and audit logic.
- `clinic/reports.py` contains CSV, PDF, and Excel exports.
- `clinic/api.py` exposes simple API endpoints using Django REST Framework.
- `clinic/management/commands/seed_demo.py` creates sample users and data.
- `templates/clinic/` contains the app screens.
- `static/clinic/app.css` contains the healthcare-themed styling.

## Learning path

1. Start with `clinic/models.py` to understand the data.
2. Read `clinic/services.py` to see the business rules.
3. Open `clinic/views.py` to learn how pages connect to models and services.
4. Edit templates in `templates/clinic/` to change the screens.
5. Add more tests in `clinic/tests.py` as you add new behavior.

## Production notes

For real deployment, switch SQLite to PostgreSQL, set `DEBUG=False`, configure HTTPS, add email sending for password reset, run behind a production server, and use managed backups.
