from collections import Counter
from datetime import timedelta
from decimal import Decimal
import math

import numpy as np
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import AuditLog, Forecast, HealthTrend, InventoryItem, InventoryTransaction, MedicineDispensed


def client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    return forwarded.split(',')[0] if forwarded else request.META.get('REMOTE_ADDR')


def log_action(user, action, entity, entity_id='', old_value=None, new_value=None, ip_address=None):
    return AuditLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action,
        entity_type=entity,
        entity_id=str(entity_id),
        old_value=old_value,
        new_value=new_value,
        ip_address=ip_address,
    )


def calculate_bmi(weight_kg, height_cm):
    if not weight_kg or not height_cm:
        return None
    height_m = Decimal(height_cm) / Decimal('100')
    if height_m <= 0:
        return None
    return round(Decimal(weight_kg) / (height_m * height_m), 2)


def bmi_status(bmi):
    if bmi is None:
        return 'Missing'
    bmi = Decimal(bmi)
    if bmi < 18.5:
        return 'Below normal'
    if bmi < 25:
        return 'Normal'
    if bmi < 30:
        return 'Above normal'
    return 'High'


@transaction.atomic
def dispense_medicine(consultation, inventory_item, quantity, user, notes=''):
    item = InventoryItem.objects.select_for_update().get(pk=inventory_item.pk)
    if item.is_expired:
        raise ValueError(f'{item.medicine_name} is expired and cannot be dispensed.')
    if item.current_quantity < quantity:
        raise ValueError(f'Not enough {item.medicine_name} stock available.')
    item.current_quantity -= quantity
    item.save(update_fields=['current_quantity', 'last_updated'])
    dispensed = MedicineDispensed.objects.create(
        consultation=consultation,
        inventory_item=item,
        quantity_dispensed=quantity,
        unit_type=item.unit_measurement,
        dosage_instructions=notes,
    )
    InventoryTransaction.objects.create(
        inventory=item,
        quantity_change=-quantity,
        transaction_reason='Dispensed',
        user=user,
        consultation_reference=consultation,
        transaction_notes=notes,
    )
    return dispensed


def weekly_consumption_series(item, days=90):
    start = timezone.localdate() - timedelta(days=days)
    rows = (
        InventoryTransaction.objects
        .filter(inventory=item, transaction_reason='Dispensed', timestamp__date__gte=start)
        .values('timestamp__date')
        .annotate(total=Sum('quantity_change'))
        .order_by('timestamp__date')
    )
    daily = Counter({row['timestamp__date']: abs(row['total'] or 0) for row in rows})
    weekly = []
    for offset in range(0, days, 7):
        total = 0
        for day_offset in range(7):
            total += daily[start + timedelta(days=offset + day_offset)]
        weekly.append(total)
    return weekly


def trend_factor(series):
    if len(series) < 2 or sum(series) == 0:
        return 'stable', 1.0
    x = np.arange(len(series))
    slope = np.polyfit(x, np.array(series), 1)[0]
    avg = np.mean(series) or 1
    ratio = slope / avg
    if ratio > 0.08:
        return 'increasing', 1.18
    if ratio < -0.08:
        return 'decreasing', 0.9
    return 'stable', 1.0


def confidence(series):
    mean = np.mean(series) if series else 0
    if mean == 0:
        return 60.0
    score = 100 - ((np.std(series) / mean) * 100)
    return round(max(35, min(score, 95)), 2)


def recommended_action(item, predicted):
    if item.current_quantity <= item.min_threshold or predicted > item.current_quantity:
        return 'Order Now'
    if predicted > item.current_quantity * 0.7:
        return 'Monitor'
    return 'Sufficient'


def generate_forecasts(periods=(7, 14, 30)):
    Forecast.objects.all().delete()
    created = []
    for item in InventoryItem.objects.all():
        series = weekly_consumption_series(item)
        avg_weekly = np.mean(series) if series else 0
        direction, tfactor = trend_factor(series)
        seasonal_factor = 1.1 if timezone.localdate().month in [6, 7, 8, 11, 12] else 1.0
        conf = confidence(series)
        for days in periods:
            weeks = days / 7
            base = avg_weekly * weeks
            predicted = math.ceil((base * tfactor * seasonal_factor) * 1.15)
            created.append(Forecast.objects.create(
                medicine=item,
                forecast_period_days=days,
                predicted_quantity=max(predicted, 0),
                confidence_percentage=conf,
                trend_direction=direction,
                recommended_action=recommended_action(item, predicted),
            ))
    return created


def extract_symptom_tokens(text):
    common = ['fever', 'cough', 'cold', 'headache', 'stomachache', 'dizziness', 'rash', 'vomiting', 'sore throat']
    lower = (text or '').lower()
    return [symptom for symptom in common if symptom in lower]


def refresh_health_trends(consultations):
    HealthTrend.objects.all().delete()
    today = timezone.localdate()
    start = today - timedelta(days=30)
    symptom_counts = Counter()
    for consultation in consultations.filter(consultation_date__gte=start):
        symptom_counts.update(extract_symptom_tokens(consultation.symptoms_reported))
    trends = []
    for symptom, count in symptom_counts.most_common(10):
        trends.append(HealthTrend.objects.create(
            trend_name=symptom.title(),
            metric_type='Symptom Frequency',
            metric_value=count,
            time_period='Last 30 days',
            date_range_start=start,
            date_range_end=today,
        ))
    return trends


def outbreak_alerts(consultations):
    today = timezone.localdate()
    recent_start = today - timedelta(days=7)
    baseline_start = today - timedelta(days=37)
    recent = Counter()
    baseline = Counter()
    for consultation in consultations.filter(consultation_date__gte=baseline_start):
        tokens = extract_symptom_tokens(consultation.symptoms_reported)
        if consultation.consultation_date >= recent_start:
            recent.update(tokens)
        else:
            baseline.update(tokens)
    alerts = []
    for symptom, count in recent.items():
        baseline_weekly = (baseline.get(symptom, 0) / 30) * 7
        if count >= 3 and count >= max(1, baseline_weekly * 2):
            alerts.append({'symptom': symptom.title(), 'recent': count, 'baseline': round(baseline_weekly, 1)})
    return alerts
