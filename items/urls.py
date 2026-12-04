
from django.urls import path
from . import views

urlpatterns = [
    path('report/', views.report_item, name='report_item'),

    path('approved/', views.approved_items, name='approved_items'),

    path('lost/', views.lost_items, name='lost_items'),

    path('found/', views.found_items, name='found_items'),

    path(
        'request/<int:item_id>/',
        views.request_item,
        name='request_item'
    ),

    path(
        'my-requests/',
        views.my_item_requests,
        name='my_item_requests'
    ),

    path(
        'update-request/<int:request_id>/',
        views.update_request_status,
        name='update_request_status'
    ),

    path(
        'my-submitted-requests/',
        views.my_submitted_requests,
        name='my_submitted_requests'
    ),
]
