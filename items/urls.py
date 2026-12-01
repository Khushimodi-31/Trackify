
from django.urls import path
from . import views

urlpatterns = [
    path('report/', views.report_item, name='report_item'),
    path('approved/', views.approved_items, name='approved_items'),
]
