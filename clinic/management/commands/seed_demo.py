from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from clinic.models import Consultation, InventoryItem, InventoryTransaction, ParentGuardian, ParentNotification, Student, UserProfile, VitalSigns
from clinic.services import calculate_bmi, dispense_medicine, generate_forecasts

PASSWORD = 'DemoPass123!'


class Command(BaseCommand):
    help = 'Create demo users, students, inventory, consultations, and forecasts.'

    def handle(self, *args, **options):
        nurse = self.user('nurse@example.com', 'Nina Nurse', UserProfile.Role.NURSE)
        staff = self.user('staff@example.com', 'Sam Staff', UserProfile.Role.STAFF)
        student_user = self.user('student@example.com', 'Sofia Student', UserProfile.Role.STUDENT)

        sofia, _ = Student.objects.get_or_create(
            student_id_number='STU-2026-001',
            defaults={
                'full_name': 'Sofia Reyes',
                'date_of_birth': timezone.localdate().replace(year=2014),
                'gender': 'Female',
                'grade_class': 'Grade 6 - Mabini',
                'contact_number': '0917-000-0001',
                'home_address': '123 Health Street, Manila',
            },
        )
        marco, _ = Student.objects.get_or_create(
            student_id_number='STU-2026-002',
            defaults={
                'full_name': 'Marco Santos',
                'date_of_birth': timezone.localdate().replace(year=2013),
                'gender': 'Male',
                'grade_class': 'Grade 7 - Rizal',
                'contact_number': '0917-000-0002',
                'home_address': '45 Clinic Avenue, Quezon City',
            },
        )
        student_user.profile.student = sofia
        student_user.profile.save()

        ParentGuardian.objects.get_or_create(student=sofia, full_name='Maria Reyes', defaults={'relationship': 'Mother', 'contact_number': '0917-111-2222', 'email': 'maria@example.com', 'is_primary': True})
        ParentGuardian.objects.get_or_create(student=marco, full_name='Jose Santos', defaults={'relationship': 'Father', 'contact_number': '0917-333-4444', 'email': 'jose@example.com', 'is_primary': True})

        paracetamol = self.item('Paracetamol 500mg', 'Analgesic', 18, 20, 120, 18)
        cetirizine = self.item('Cetirizine 10mg', 'Antihistamine', 55, 15, 100, 24)
        oral_salts = self.item('Oral Rehydration Salts', 'Hydration', 8, 12, 80, 12)

        self.consult(sofia, nurse, paracetamol, 'Fever', 'fever and headache', 2, 38.2, 41, 146)
        self.consult(marco, staff, cetirizine, 'Allergy', 'rash and dizziness', 1, 37.0, 48, 152)
        self.consult(sofia, nurse, oral_salts, 'Stomachache', 'stomachache and vomiting', 1, 37.6, 41, 146)

        for week in range(1, 10):
            InventoryTransaction.objects.get_or_create(
                inventory=paracetamol,
                quantity_change=-(3 + week % 4),
                transaction_reason='Dispensed',
                transaction_notes='Historical demo consumption',
                timestamp=timezone.now() - timedelta(days=week * 7),
            )
        generate_forecasts()
        self.stdout.write(self.style.SUCCESS('Demo data created. Password for all demo users: DemoPass123!'))

    def user(self, email, name, role):
        first, _, last = name.partition(' ')
        user, created = User.objects.get_or_create(username=email, defaults={'email': email, 'first_name': first, 'last_name': last})
        if created:
            user.set_password(PASSWORD)
            user.save()
        UserProfile.objects.get_or_create(user=user, defaults={'role': role})
        return user

    def item(self, name, category, qty, minimum, maximum, months_until_expiry):
        item, _ = InventoryItem.objects.get_or_create(
            medicine_name=name,
            defaults={
                'category_type': category,
                'current_quantity': qty,
                'min_threshold': minimum,
                'max_capacity': maximum,
                'unit_measurement': 'pcs',
                'supplier_name': 'Campus Supplier',
                'unit_cost': 5,
                'expiration_date': timezone.localdate() + timedelta(days=30 * months_until_expiry),
                'batch_lot_number': f'LOT-{name[:3].upper()}-001',
                'storage_location': 'Clinic Cabinet A',
            },
        )
        return item

    def consult(self, student, user, medicine, complaint, symptoms, qty, temp, weight, height):
        consultation, created = Consultation.objects.get_or_create(
            student=student,
            chief_complaint=complaint,
            symptoms_reported=symptoms,
            defaults={'severity_1_to_10': 4, 'treatment_provided': 'Rest, hydration, and observation.', 'created_by': user},
        )
        if created:
            VitalSigns.objects.create(
                consultation=consultation,
                temperature_celsius=temp,
                blood_pressure_sys=110,
                blood_pressure_dia=70,
                heart_rate_bpm=88,
                respiratory_rate_bpm=18,
                weight_kg=weight,
                height_cm=height,
                bmi_calculated=calculate_bmi(weight, height),
            )
            ParentNotification.objects.create(consultation=consultation, notification_status=ParentNotification.Status.CALL, time_notified=timezone.now(), method_details='Called primary guardian')
            try:
                dispense_medicine(consultation, medicine, qty, user, 'Demo dosage')
            except ValueError:
                pass
