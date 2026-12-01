
from django.db import models
from django.conf import settings


class Item(models.Model):

    ITEM_TYPES = [
        ('lost', 'Lost'),
        ('found', 'Found'),
    ]

    CATEGORIES = [
        ('electronics', 'Electronics'),
        ('documents', 'Documents / ID Cards'),
        ('accessories', 'Accessories'),
        ('bags', 'Bags'),
        ('stationery', 'Stationery'),
        ('clothing', 'Clothing'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('recovered', 'Recovered'),
        ('closed', 'Closed'),
    ]

    APPROVAL_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    title = models.CharField(max_length=150)
    description = models.TextField()

    item_type = models.CharField(
        max_length=10,
        choices=ITEM_TYPES
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORIES
    )

    colour = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=150)
    date = models.DateField()

    image = models.ImageField(
        upload_to='items/',
        blank=True,
        null=True
    )

    # Item recovery lifecycle status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='open'
    )

    # Admin approval status
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_CHOICES,
        default='pending'
    )

    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reported_items'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.item_type}"


class ItemRequest(models.Model):

    REQUEST_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name='item_requests'
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_item_requests'
    )

    message = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Request for {self.item.title} by {self.requested_by}"
