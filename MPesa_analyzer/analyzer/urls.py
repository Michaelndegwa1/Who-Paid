# M-Pesa_analyzer/urls.py
from django.urls import path
from . import views

app_name = 'analyzer'

urlpatterns = [
    path('', views.UploadPDFView.as_view(), name='upload'),
    path('overview/', views.OverviewView.as_view(), name='overview'),
    path('filter-sender/', views.FilterSenderView.as_view(), name='filter_sender'),
    path('filter-sender/export/excel/', views.FilterSenderExportExcelView.as_view(), name='filter_sender_export_excel'),
    path('filter-sender/export/pdf/', views.FilterSenderExportPDFView.as_view(), name='filter_sender_export_pdf'),
    path('raw-data/', views.RawDataView.as_view(), name='raw_data'),
    path('delete-upload/<int:pdf_id>/', views.DeleteUploadView.as_view(), name='delete_upload'),
    path('health/', views.health_check, name='health_check'),
]