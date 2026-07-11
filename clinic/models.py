from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import date  # ✅ ADD THIS IMPORT


class UserProfile(models.Model):
    class Role(models.TextChoices):
        NURSE = 'NURSE', 'Clinic Nurse'
        STAFF = 'STAFF', 'Clinic Staff'
        STUDENT = 'STUDENT', 'Student'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=Role.choices)
    student = models.OneToOneField('Student', on_delete=models.SET_NULL, null=True, blank=True, related_name='portal_user')

    def __str__(self):
        return f'{self.user.email} - {self.get_role_display()}'


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=120)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=80, blank=True)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']


class Student(models.Model):
    full_name = models.CharField(max_length=160)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=20, blank=True)
    grade_class = models.CharField(max_length=40)
    student_id_number = models.CharField(max_length=50, unique=True)
    contact_number = models.CharField(max_length=40, blank=True)
    home_address = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def age(self):
        today = timezone.localdate()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))

    def __str__(self):
        return self.full_name


class ParentGuardian(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='guardians')
    full_name = models.CharField(max_length=160)
    relationship = models.CharField(max_length=80)
    contact_number = models.CharField(max_length=40)
    email = models.EmailField(blank=True)
    home_address = models.TextField(blank=True)
    occupation = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class MedicalHistory(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='medical_history')
    condition_name = models.CharField(max_length=160)
    diagnosis_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=60, default='Active')
    details_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Allergy(models.Model):
    class Severity(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='allergies')
    allergen_name = models.CharField(max_length=120)
    severity_level = models.CharField(max_length=20, choices=Severity.choices)
    reaction_symptoms = models.TextField(blank=True)
    date_identified = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Vaccination(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='vaccinations')
    vaccine_name = models.CharField(max_length=120)
    vaccination_date = models.DateField()
    healthcare_provider = models.CharField(max_length=160, blank=True)
    next_dose_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Consultation(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='consultations')
    consultation_date = models.DateField(default=timezone.localdate)
    consultation_time = models.TimeField(default=timezone.localtime)
    chief_complaint = models.CharField(max_length=200)
    symptoms_reported = models.TextField()
    duration_symptoms = models.CharField(max_length=80, blank=True)
    severity_1_to_10 = models.PositiveSmallIntegerField(default=1)
    physical_exam_findings = models.TextField(blank=True)
    treatment_provided = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-consultation_date', '-consultation_time']


class VitalSigns(models.Model):
    consultation = models.OneToOneField(Consultation, on_delete=models.CASCADE, related_name='vital_signs')
    temperature_celsius = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    blood_pressure_sys = models.PositiveSmallIntegerField(null=True, blank=True)
    blood_pressure_dia = models.PositiveSmallIntegerField(null=True, blank=True)
    heart_rate_bpm = models.PositiveSmallIntegerField(null=True, blank=True)
    respiratory_rate_bpm = models.PositiveSmallIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    bmi_calculated = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class InventoryItem(models.Model):
    medicine_name = models.CharField(max_length=160)
    category_type = models.CharField(max_length=80)
    current_quantity = models.PositiveIntegerField(default=0)
    min_threshold = models.PositiveIntegerField(default=10)
    max_capacity = models.PositiveIntegerField(default=100)
    unit_measurement = models.CharField(max_length=40, default='pcs')
    supplier_name = models.CharField(max_length=160, blank=True)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expiration_date = models.DateField()
    batch_lot_number = models.CharField(max_length=80, blank=True)
    storage_location = models.CharField(max_length=120, blank=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_expired(self):
        return self.expiration_date <= timezone.localdate()

    @property
    def status(self):
        if self.is_expired:
            return 'Expired'
        if self.current_quantity <= self.min_threshold:
            return 'Low Stock'
        return 'Active'

    def __str__(self):
        return self.medicine_name


class InventoryTransaction(models.Model):
    inventory = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='transactions')
    quantity_change = models.IntegerField()
    transaction_reason = models.CharField(max_length=80)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    consultation_reference = models.ForeignKey(Consultation, null=True, blank=True, on_delete=models.SET_NULL)
    transaction_notes = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)


class MedicineDispensed(models.Model):
    consultation = models.ForeignKey(Consultation, on_delete=models.CASCADE, related_name='medicines_dispensed')
    inventory_item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name='dispensings')
    quantity_dispensed = models.PositiveIntegerField()
    unit_type = models.CharField(max_length=40, default='pcs')
    dosage_instructions = models.TextField(blank=True)
    duration_days = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)


class ParentNotification(models.Model):
    class Status(models.TextChoices):
        NOT_YET = 'NOT_YET', 'Not yet'
        PRESENT = 'PRESENT', 'Already present'
        CALL = 'CALL', 'Via call'
        SMS = 'SMS', 'Via SMS'
        NOTE = 'NOTE', 'Via note'

    consultation = models.OneToOneField(Consultation, on_delete=models.CASCADE, related_name='parent_notification')
    notification_status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_YET)
    time_notified = models.DateTimeField(null=True, blank=True)
    method_details = models.CharField(max_length=200, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Forecast(models.Model):
    medicine = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='forecasts')
    forecast_date_generated = models.DateField(default=timezone.localdate)
    forecast_period_days = models.PositiveSmallIntegerField()
    predicted_quantity = models.PositiveIntegerField()
    confidence_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    trend_direction = models.CharField(max_length=30)
    recommended_action = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['medicine__medicine_name', 'forecast_period_days']


class ForecastAccuracy(models.Model):
    medicine = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='forecast_accuracy')
    forecast_period = models.PositiveSmallIntegerField()
    predicted_qty = models.PositiveIntegerField()
    actual_qty = models.PositiveIntegerField()
    accuracy_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)


class HealthTrend(models.Model):
    trend_name = models.CharField(max_length=120)
    metric_type = models.CharField(max_length=80)
    metric_value = models.DecimalField(max_digits=10, decimal_places=2)
    time_period = models.CharField(max_length=80)
    date_range_start = models.DateField()
    date_range_end = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)


class RecordRequest(models.Model):
    class RequestType(models.TextChoices):
        PROFILE = 'PROFILE', 'Health Profile'
        CONSULTATIONS = 'CONSULTATIONS', 'Consultations'
        ALL = 'ALL', 'All Records'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved/Ready'
        REJECTED = 'REJECTED', 'Rejected'

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='record_requests')
    request_type = models.CharField(max_length=30, choices=RequestType.choices)
    request_status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING)
    submission_date = models.DateTimeField(auto_now_add=True)
    approved_date = models.DateTimeField(null=True, blank=True)
    approved_by_nurse = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    rejection_reason = models.TextField(blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
