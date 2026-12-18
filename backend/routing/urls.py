from django.urls import path

from routing import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("routes/plan/", views.plan_routes, name="plan-routes"),
]