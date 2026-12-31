from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('audit/<int:site_id>/', views.start_audit, name='start_audit'),
    path('job-status/<int:job_id>/', views.job_status, name='job_status'),
]
