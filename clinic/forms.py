from django import forms
import re

from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Consultation, InventoryItem, ParentNotification, RecordRequest, Student, VitalSigns


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email')


class SignUpForm(UserCreationForm):
    email = forms.EmailField()
    full_name = forms.CharField(max_length=160)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    gender = forms.ChoiceField(choices=[('', 'Select gender'), ('Female', 'Female'), ('Male', 'Male'), ('Other', 'Other')], required=False)
    grade_class = forms.CharField(max_length=40, label='Grade and section')
    student_id_number = forms.CharField(max_length=50, label='Student ID number')
    contact_number = forms.CharField(max_length=40, required=False)
    home_address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    class Meta:
        model = User
        fields = ['email', 'full_name', 'date_of_birth', 'gender', 'grade_class', 'student_id_number', 'contact_number', 'home_address', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password1(self):
        password = self.cleaned_data.get('password1', '')
        if len(password) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Z]', password):
            raise forms.ValidationError('Password must include at least one uppercase letter.')
        if not re.search(r'[a-z]', password):
            raise forms.ValidationError('Password must include at least one lowercase letter.')
        if not re.search(r'\d', password):
            raise forms.ValidationError('Password must include at least one number.')
        if not re.search(r'[^A-Za-z0-9]', password):
            raise forms.ValidationError('Password must include at least one special character.')
        return password

    def clean_student_id_number(self):
        student_id_number = self.cleaned_data['student_id_number'].strip()
        if Student.objects.filter(student_id_number=student_id_number).exists():
            raise forms.ValidationError('A student record with this ID already exists.')
        return student_id_number

    def save_student(self):
        return Student.objects.create(
            full_name=self.cleaned_data['full_name'].strip(),
            date_of_birth=self.cleaned_data['date_of_birth'],
            gender=self.cleaned_data.get('gender', ''),
            grade_class=self.cleaned_data['grade_class'].strip(),
            student_id_number=self.cleaned_data['student_id_number'].strip(),
            contact_number=self.cleaned_data.get('contact_number', '').strip(),
            home_address=self.cleaned_data.get('home_address', '').strip(),
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email'].lower()
        full_name = self.cleaned_data['full_name'].strip()
        first_name, _, last_name = full_name.partition(' ')
        user.username = email
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        if commit:
            user.save()
        return user


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['full_name', 'date_of_birth', 'gender', 'grade_class', 'student_id_number', 'contact_number', 'home_address']
        widgets = {'date_of_birth': forms.DateInput(attrs={'type': 'date'})}


class ConsultationForm(forms.ModelForm):
    class Meta:
        model = Consultation
        fields = ['student', 'chief_complaint', 'symptoms_reported', 'duration_symptoms', 'severity_1_to_10', 'physical_exam_findings', 'treatment_provided']


class VitalSignsForm(forms.ModelForm):
    class Meta:
        model = VitalSigns
        fields = ['temperature_celsius', 'blood_pressure_sys', 'blood_pressure_dia', 'heart_rate_bpm', 'respiratory_rate_bpm', 'weight_kg', 'height_cm']


class InventoryItemForm(forms.ModelForm):
    class Meta:
        model = InventoryItem
        fields = ['medicine_name', 'category_type', 'current_quantity', 'min_threshold', 'max_capacity', 'unit_measurement', 'supplier_name', 'unit_cost', 'expiration_date', 'batch_lot_number', 'storage_location']
        widgets = {'expiration_date': forms.DateInput(attrs={'type': 'date'})}


class DispenseMedicineForm(forms.Form):
    medicine = forms.ModelChoiceField(queryset=InventoryItem.objects.none())
    quantity = forms.IntegerField(min_value=1)
    dosage_instructions = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['medicine'].queryset = InventoryItem.objects.order_by('medicine_name')


class ParentNotificationForm(forms.ModelForm):
    class Meta:
        model = ParentNotification
        fields = ['notification_status', 'time_notified', 'method_details', 'remarks']
        widgets = {'time_notified': forms.DateTimeInput(attrs={'type': 'datetime-local'})}


class RecordRequestForm(forms.ModelForm):
    class Meta:
        model = RecordRequest
        fields = ['request_type', 'remarks']
