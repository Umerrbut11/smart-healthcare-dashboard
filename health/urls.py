from django.urls import path

from health import views

app_name = "health"

urlpatterns = [
    path("", views.home_redirect, name="home"),
    path("input/", views.input_view, name="input"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("api/chart-data/", views.chart_data_api, name="chart_data"),
    path("analysis/", views.analysis_view, name="analysis"),
    path("advice/", views.advice_view, name="advice"),
    path("reminders/", views.reminders_view, name="reminders"),
    path("database/", views.database_view, name="database"),
    path("database/<int:record_id>/delete/", views.delete_record_view, name="delete_record"),
    path("toggle-theme/", views.toggle_theme, name="toggle_theme"),
]
