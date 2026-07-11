from django.contrib import admin

from .models import (
    Allergy, AuditLog, Consultation, Forecast, ForecastAccuracy, HealthTrend, InventoryItem,
    InventoryTransaction, MedicalHistory, MedicineDispensed, ParentGuardian, ParentNotification,
    RecordRequest, Student, UserProfile, Vaccination, VitalSigns,
)

admin.site.site_header = 'School Clinic Admin'

for model in [
    UserProfile, AuditLog, Student, ParentGuardian, MedicalHistory, Allergy, Vaccination,
    Consultation, VitalSigns, InventoryItem, InventoryTransaction, MedicineDispensed,
    ParentNotification, Forecast, ForecastAccuracy, HealthTrend, RecordRequest,
]:
    admin.site.register(model)
