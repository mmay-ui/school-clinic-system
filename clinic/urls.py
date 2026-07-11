from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views
from .api import ConsultationViewSet, ForecastViewSet, InventoryViewSet, StudentViewSet

router = DefaultRouter()
router.register('students', StudentViewSet)
router.register('inventory', InventoryViewSet)
router.register('consultations', ConsultationViewSet)
router.register('forecasts', ForecastViewSet)

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('', views.dashboard, name='dashboard'),
    path('students/', views.student_list, name='student_list'),
    path('students/new/', views.student_create, name='student_create'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/<int:pk>/pdf/', views.student_record_pdf, name='student_record_pdf'),
    path('consultations/new/', views.consultation_create, name='consultation_create'),
    path('inventory/', views.inventory_list, name='inventory_list'),
    path('inventory/new/', views.inventory_create, name='inventory_create'),
    path('forecasts/', views.forecasts, name='forecasts'),
    path('requests/', views.record_requests, name='record_requests'),
    path('requests/<int:pk>/<str:decision>/', views.decide_record_request, name='decide_record_request'),
    path('reports/consultations.csv', views.consultation_report_csv, name='consultation_report_csv'),
    path('reports/inventory.xlsx', views.inventory_report_excel, name='inventory_report_excel'),
    path('api/', include(router.urls)),
]
