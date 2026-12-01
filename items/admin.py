
from django.contrib import admin
from .models import Item, ItemRequest


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'item_type',
        'category',
        'location',
        'status',
        'approval_status',
        'reported_by',
    )

    list_filter = (
        'item_type',
        'category',
        'status',
        'approval_status',
    )

    search_fields = (
        'title',
        'description',
        'location',
        'reported_by__username',
    )

    list_editable = (
        'status',
        'approval_status',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    ordering = ('-created_at',)


@admin.register(ItemRequest)
class ItemRequestAdmin(admin.ModelAdmin):

    list_display = (
        'item',
        'requested_by',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'item__title',
        'requested_by__username',
        'message',
    )

    list_editable = ('status',)

    readonly_fields = ('created_at',)

    ordering = ('-created_at',)
