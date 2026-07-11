import csv
from io import BytesIO, StringIO

from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def consultation_csv(consultations):
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(['Date', 'Student', 'Grade', 'Complaint', 'Symptoms', 'Treatment'])
    for item in consultations:
        writer.writerow([item.consultation_date, item.student.full_name, item.student.grade_class, item.chief_complaint, item.symptoms_reported, item.treatment_provided])
    response = HttpResponse(buffer.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="consultations.csv"'
    return response


def inventory_excel(items):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Inventory'
    sheet.append(['Medicine', 'Category', 'Quantity', 'Minimum', 'Maximum', 'Status', 'Expiration'])
    for item in items:
        sheet.append([item.medicine_name, item.category_type, item.current_quantity, item.min_threshold, item.max_capacity, item.status, item.expiration_date.isoformat()])
    output = BytesIO()
    workbook.save(output)
    response = HttpResponse(output.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="inventory.xlsx"'
    return response


def student_pdf(student):
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    width, height = letter
    y = height - 50
    pdf.setFont('Helvetica-Bold', 16)
    pdf.drawString(50, y, 'Student Health Record')
    y -= 35
    pdf.setFont('Helvetica', 10)
    rows = [
        ('Name', student.full_name),
        ('Student ID', student.student_id_number),
        ('Age', str(student.age)),
        ('Grade', student.grade_class),
        ('Contact', student.contact_number),
        ('Address', student.home_address),
        ('guardian', student.parentguardian),
    ]

   
    for label, value in rows:
        pdf.drawString(50, y, f'{label}: {value}')
        y -= 18
    y -= 10
    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawString(50, y, 'Recent Consultations')
    y -= 22
    pdf.setFont('Helvetica', 9)
    for consultation in student.consultations.all()[:8]:
        pdf.drawString(50, y, f'{consultation.consultation_date} - {consultation.chief_complaint} - {consultation.treatment_provided[:80]}')
        y -= 16
        if y < 60:
            pdf.showPage()
            y = height - 50
    pdf.setFont('Helvetica-Oblique', 8)
    pdf.drawString(50, 35, 'Confidential school clinic record. Generated for approved access only.')
    pdf.save()
    response = HttpResponse(output.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{student.student_id_number}-health-record.pdf"'
    return response
