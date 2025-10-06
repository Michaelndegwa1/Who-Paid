# M-Pesa_analyzer/urls.py
from django.urls import path
from . import views

app_name = 'analyzer'

urlpatterns = [
    path('', views.UploadPDFView.as_view(), name='upload'),
    path('overview/', views.OverviewView.as_view(), name='overview'),
    path('filter-sender/', views.FilterSenderView.as_view(), name='filter_sender'),
    path('raw-data/', views.RawDataView.as_view(), name='raw_data'),
]