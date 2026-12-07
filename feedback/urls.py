from django.urls import path

from . import views

urlpatterns = [
    path('client-error/', views.client_error, name='client_error'),
    path("raporteaza/", views.report_error, name="report_error"),
]
