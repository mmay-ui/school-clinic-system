from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Consultation, Forecast, InventoryItem, Student


class StudentSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = Student
        fields = ['id', 'full_name', 'student_id_number', 'grade_class', 'age', 'is_archived']


class InventorySerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = ['id', 'medicine_name', 'category_type', 'current_quantity', 'min_threshold', 'expiration_date', 'status']


class ConsultationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = Consultation
        fields = ['id', 'student', 'student_name', 'consultation_date', 'chief_complaint', 'symptoms_reported', 'treatment_provided']


class ForecastSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source='medicine.medicine_name', read_only=True)

    class Meta:
        model = Forecast
        fields = ['id', 'medicine_name', 'forecast_period_days', 'predicted_quantity', 'confidence_percentage', 'trend_direction', 'recommended_action']


class StudentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Student.objects.filter(is_archived=False)
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]


class InventoryViewSet(viewsets.ModelViewSet):
    queryset = InventoryItem.objects.all()
    serializer_class = InventorySerializer
    permission_classes = [IsAuthenticated]


class ConsultationViewSet(viewsets.ModelViewSet):
    queryset = Consultation.objects.select_related('student').all()
    serializer_class = ConsultationSerializer
    permission_classes = [IsAuthenticated]


class ForecastViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Forecast.objects.select_related('medicine').all()
    serializer_class = ForecastSerializer
    permission_classes = [IsAuthenticated]
