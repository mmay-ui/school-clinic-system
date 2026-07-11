from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Consultation, InventoryItem, Student, UserProfile, VitalSigns
from .services import calculate_bmi, dispense_medicine, generate_forecasts


class ClinicServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='nurse@example.com', email='nurse@example.com', password='DemoPass123!')
        UserProfile.objects.create(user=self.user, role=UserProfile.Role.NURSE)
        self.student = Student.objects.create(full_name='Test Student', date_of_birth='2014-01-01', grade_class='Grade 6', student_id_number='T-001')
        self.item = InventoryItem.objects.create(medicine_name='Paracetamol', category_type='Analgesic', current_quantity=20, min_threshold=5, max_capacity=100, unit_measurement='pcs', expiration_date=timezone.localdate() + timedelta(days=365))
        self.consultation = Consultation.objects.create(student=self.student, chief_complaint='Fever', symptoms_reported='fever and headache', created_by=self.user)

    def test_bmi_calculation(self):
        self.assertEqual(str(calculate_bmi(50, 160)), '19.53')

    def test_dispensing_deducts_inventory(self):
        dispense_medicine(self.consultation, self.item, 3, self.user, 'After meals')
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_quantity, 17)

    def test_forecast_generation(self):
        dispense_medicine(self.consultation, self.item, 2, self.user, 'Demo')
        forecasts = generate_forecasts()
        self.assertEqual(len(forecasts), 3)

    def test_signup_rejects_weak_password(self):
        response = self.client.post('/signup/', {
            'email': 'weak@example.com',
            'full_name': 'Weak Password',
            'date_of_birth': '2012-05-01',
            'gender': 'Male',
            'grade_class': 'Grade 6',
            'student_id_number': 'SIGNUP-001',
            'contact_number': '09170000000',
            'home_address': 'Test address',
            'password1': 'password',
            'password2': 'password',
        })
        self.assertContains(response, 'Password must include at least one uppercase letter.')
        self.assertFalse(User.objects.filter(email='weak@example.com').exists())

    def test_signup_creates_student_profile(self):
        response = self.client.post('/signup/', {
            'email': 'student2@example.com',
            'full_name': 'Second Student',
            'date_of_birth': '2012-05-01',
            'gender': 'Female',
            'grade_class': 'Grade 6',
            'student_id_number': 'SIGNUP-002',
            'contact_number': '09170000001',
            'home_address': 'Test address',
            'password1': 'Strong123!',
            'password2': 'Strong123!',
        })
        self.assertRedirects(response, '/')
        user = User.objects.get(email='student2@example.com')
        self.assertEqual(user.profile.role, UserProfile.Role.STUDENT)
        self.assertEqual(user.profile.student.student_id_number, 'SIGNUP-002')
