# Build Steps Explained

## 1. Create the Django project

The project starts with `manage.py`, `school_clinic_project/settings.py`, and `school_clinic_project/urls.py`. These files tell Django where the settings are, which apps are installed, and which URLs exist.

## 2. Create the clinic app

The `clinic` app contains the real system: student records, consultations, inventory, forecasting, health trends, reports, and record requests.

## 3. Design the database

The PRD database overview is translated into Django models in `clinic/models.py`. Each class becomes a table after running migrations.

## 4. Add business rules

Rules that should not live directly in pages are in `clinic/services.py`. Examples are BMI calculation, inventory deduction, forecast generation, audit logging, and outbreak detection.

## 5. Add forms and pages

`clinic/forms.py` defines safe input forms. `clinic/views.py` receives requests, validates forms, calls services, and sends data to templates.

## 6. Add reports

`clinic/reports.py` creates CSV, Excel, and PDF files using the libraries listed in the PRD.

## 7. Add API endpoints

`clinic/api.py` exposes selected data through Django REST Framework. This is useful if a future frontend or mobile wrapper needs the same data.

## 8. Add demo data

`python manage.py seed_demo` creates test users, students, inventory items, consultations, transactions, and forecasts.

## 9. Run and test

Use `python manage.py test` to confirm the core services work, then `python manage.py runserver` to open the web app.

## 10. Improve for production

Before real use, add PostgreSQL, email settings, HTTPS, stronger environment secrets, backups, and deployment configuration.
