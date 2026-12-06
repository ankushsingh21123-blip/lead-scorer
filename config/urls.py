from django.urls import path

from scoring import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/leads", views.leads_collection, name="leads_collection"),
    path("api/leads/<int:lead_id>", views.lead_detail, name="lead_detail"),
    path("api/stats", views.stats, name="stats"),
    path("api/health", views.health, name="health"),
]
