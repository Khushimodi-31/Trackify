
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

    path(
        'my-notifications/', 
         views.my_notifications, 
         name='my_notifications'
         
    ),

    path(
        'match/<int:match_id>/',
        views.match_details,
        name='match_details'
    ),

    path(
    'match/<int:match_id>/mark-recovered/',
    views.mark_match_recovered,
    name='mark_match_recovered'
    ),

    path(
        'match/<int:match_id>/update/',
        views.update_match_status,
        name='update_match_status'
    ),

    path(
    'update-approval/<int:item_id>/',
    views.update_item_approval,
    name='update_item_approval'
    ),

    path(
    'delete-item/<int:item_id>/',
    views.delete_item,
    name='delete_item'
    ),

    path(
    'admin-delete-item/<int:item_id>/',
    views.admin_delete_item,
    name='admin_delete_item'
    ),

    path(
    'match/<int:match_id>/contact-consent/',
    views.update_contact_consent,
    name='update_contact_consent'
    ),

    path(
    'request/<int:request_id>/contact-consent/',
    views.update_request_contact_consent,
    name='update_request_contact_consent'
    ),

    path(
    'request/<int:request_id>/contact-details/',
    views.request_contact_details,
    name='request_contact_details'
    ),

]
