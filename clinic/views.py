from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ConsultationForm, DispenseMedicineForm, InventoryItemForm, ParentNotificationForm, RecordRequestForm, SignUpForm, StudentForm, VitalSignsForm
from .models import Consultation, Forecast, InventoryItem, RecordRequest, Student, UserProfile, VitalSigns
from .reports import consultation_csv, inventory_excel, student_pdf
from .services import bmi_status, calculate_bmi, client_ip, dispense_medicine, generate_forecasts, log_action, outbreak_alerts, refresh_health_trends


def role(user):
    return getattr(getattr(user, 'profile', None), 'role', None)


def nurse_required(user):
    return role(user) == UserProfile.Role.NURSE


def staff_or_nurse(user):
    return role(user) in [UserProfile.Role.NURSE, UserProfile.Role.STAFF]


def signup(request):
    form = SignUpForm(request.POST or None)
    if form.is_valid():
        with transaction.atomic():
            user = form.save()
            student = form.save_student()
            UserProfile.objects.create(user=user, role=UserProfile.Role.STUDENT, student=student)
        log_action(user, 'Created student account', 'User', user.id, new_value={'email': user.email, 'student_id': student.id}, ip_address=client_ip(request))
        login(request, user)
        messages.success(request, 'Account created and linked to your student record.')
        return redirect('dashboard')
    return render(request, 'clinic/signup.html', {'form': form})


@login_required
def dashboard(request):
    consultations = Consultation.objects.select_related('student').all()
    if role(request.user) == UserProfile.Role.STUDENT and request.user.profile.student:
        consultations = consultations.filter(student=request.user.profile.student)
    refresh_health_trends(Consultation.objects.all())
    context = {
        'student_count': Student.objects.filter(is_archived=False).count(),
        'today_count': consultations.filter(consultation_date=timezone.localdate()).count(),
        'low_stock_count': sum(1 for item in InventoryItem.objects.all() if item.status == 'Low Stock'),
        'expired_count': sum(1 for item in InventoryItem.objects.all() if item.status == 'Expired'),
        'recent_consultations': consultations[:8],
        'alerts': outbreak_alerts(Consultation.objects.all()),
        'top_symptoms': Consultation.objects.values('chief_complaint').annotate(total=Count('id')).order_by('-total')[:6],
        'forecasts': Forecast.objects.select_related('medicine')[:6],
    }
    return render(request, 'clinic/dashboard.html', context)


@login_required
def student_list(request):
    if role(request.user) == UserProfile.Role.STUDENT:
        return redirect('student_detail', pk=request.user.profile.student_id)
    query = request.GET.get('q', '')
    students = Student.objects.filter(is_archived=False)
    if query:
        students = students.filter(full_name__icontains=query)
    return render(request, 'clinic/student_list.html', {'students': students, 'query': query})


@login_required
def student_create(request):
    if not nurse_required(request.user):
        messages.error(request, 'Only Clinic Nurses can add student records.')
        return redirect('student_list')
    form = StudentForm(request.POST or None)
    if form.is_valid():
        student = form.save()
        log_action(request.user, 'Created student', 'Student', student.id, new_value={'name': student.full_name}, ip_address=client_ip(request))
        messages.success(request, 'Student profile created.')
        return redirect('student_detail', pk=student.pk)
    return render(request, 'clinic/form_page.html', {'title': 'Add Student', 'form': form})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if role(request.user) == UserProfile.Role.STUDENT and request.user.profile.student_id != student.id:
        messages.error(request, 'Students can only view their own approved records.')
        return redirect('dashboard')
    return render(request, 'clinic/student_detail.html', {'student': student})


@login_required
def consultation_create(request):
    if not staff_or_nurse(request.user):
        messages.error(request, 'Only clinic users can record consultations.')
        return redirect('dashboard')
    consultation_form = ConsultationForm(request.POST or None)
    vital_form = VitalSignsForm(request.POST or None)
    dispense_form = DispenseMedicineForm(request.POST or None)
    notify_form = ParentNotificationForm(request.POST or None)
    if request.method == 'POST' and consultation_form.is_valid() and vital_form.is_valid() and notify_form.is_valid():
        consultation = consultation_form.save(commit=False)
        consultation.created_by = request.user
        consultation.save()
        vital = vital_form.save(commit=False)
        vital.consultation = consultation
        vital.bmi_calculated = calculate_bmi(vital.weight_kg, vital.height_cm)
        vital.save()
        notification = notify_form.save(commit=False)
        notification.consultation = consultation
        notification.save()
        if nurse_required(request.user) and dispense_form.is_valid() and dispense_form.cleaned_data.get('medicine'):
            try:
                dispense_medicine(consultation, dispense_form.cleaned_data['medicine'], dispense_form.cleaned_data['quantity'], request.user, dispense_form.cleaned_data['dosage_instructions'])
            except ValueError as exc:
                messages.warning(request, str(exc))
        log_action(request.user, 'Created consultation', 'Consultation', consultation.id, ip_address=client_ip(request))
        messages.success(request, f'Consultation saved. BMI status: {bmi_status(vital.bmi_calculated)}')
        return redirect('student_detail', pk=consultation.student_id)
    return render(request, 'clinic/consultation_form.html', {
        'consultation_form': consultation_form,
        'vital_form': vital_form,
        'dispense_form': dispense_form,
        'notify_form': notify_form,
        'can_dispense': nurse_required(request.user),
    })


@login_required
def inventory_list(request):
    items = InventoryItem.objects.all().order_by('medicine_name')
    return render(request, 'clinic/inventory_list.html', {'items': items})


@login_required
def inventory_create(request):
    if not staff_or_nurse(request.user):
        messages.error(request, 'Only clinic users can update inventory.')
        return redirect('inventory_list')
    form = InventoryItemForm(request.POST or None)
    if form.is_valid():
        item = form.save()
        log_action(request.user, 'Created inventory item', 'InventoryItem', item.id, new_value={'name': item.medicine_name}, ip_address=client_ip(request))
        messages.success(request, 'Inventory item saved.')
        return redirect('inventory_list')
    return render(request, 'clinic/form_page.html', {'title': 'Add Medicine', 'form': form})


@login_required
def forecasts(request):
    if nurse_required(request.user) and request.GET.get('refresh') == '1':
        generate_forecasts()
        messages.success(request, 'Forecasts refreshed.')
    forecasts_qs = Forecast.objects.select_related('medicine').all()
    return render(request, 'clinic/forecasts.html', {'forecasts': forecasts_qs})


@login_required
def record_requests(request):
    if role(request.user) == UserProfile.Role.STUDENT:
        student = request.user.profile.student
        form = RecordRequestForm(request.POST or None)
        if form.is_valid():
            record_request = form.save(commit=False)
            record_request.student = student
            record_request.save()
            log_action(request.user, 'Submitted record request', 'RecordRequest', record_request.id, ip_address=client_ip(request))
            messages.success(request, 'Request submitted.')
            return redirect('record_requests')
        requests = RecordRequest.objects.filter(student=student)
        return render(request, 'clinic/record_requests.html', {'form': form, 'requests': requests})
    requests = RecordRequest.objects.select_related('student').all().order_by('-submission_date')
    return render(request, 'clinic/record_requests.html', {'requests': requests})


@login_required
def decide_record_request(request, pk, decision):
    if not nurse_required(request.user):
        messages.error(request, 'Only Clinic Nurses can approve or reject requests.')
        return redirect('record_requests')
    record_request = get_object_or_404(RecordRequest, pk=pk)
    if decision == 'approve':
        record_request.request_status = RecordRequest.Status.APPROVED
        record_request.approved_date = timezone.now()
        record_request.approved_by_nurse = request.user
    else:
        record_request.request_status = RecordRequest.Status.REJECTED
        record_request.rejection_reason = 'Rejected by clinic nurse.'
    record_request.save()
    log_action(request.user, f'{decision.title()}d record request', 'RecordRequest', record_request.id, ip_address=client_ip(request))
    messages.success(request, 'Request updated.')
    return redirect('record_requests')


@login_required
def student_record_pdf(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if role(request.user) == UserProfile.Role.STUDENT and request.user.profile.student_id != student.id:
        messages.error(request, 'Students can only download their own records.')
        return redirect('dashboard')
    log_action(request.user, 'Downloaded student PDF', 'Student', student.id, ip_address=client_ip(request))
    return student_pdf(student)


@login_required
def consultation_report_csv(request):
    return consultation_csv(Consultation.objects.select_related('student').all())


@login_required
def inventory_report_excel(request):
    return inventory_excel(InventoryItem.objects.all())
