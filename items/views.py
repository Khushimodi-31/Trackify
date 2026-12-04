
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .forms import ItemForm, ItemRequestForm
from .models import Item, ItemRequest


@login_required(login_url='login')
def report_item(request):

    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)

        if form.is_valid():
            item = form.save(commit=False)
            item.reported_by = request.user
            item.save()

            messages.success(
                request,
                'Your item has been reported successfully! It is now pending admin approval.'
            )

            return redirect('report_item')
    else:
        form = ItemForm()

    return render(request, 'items/report_item.html', {'form': form})



def approved_items(request):

    items = Item.objects.filter(
        approval_status='approved',
        status='open'
    ).order_by('-created_at')

    requested_item_ids = []

    if request.user.is_authenticated:
        requested_item_ids = list(
            ItemRequest.objects.filter(
                requested_by=request.user
            ).values_list('item_id', flat=True)
        )

    return render(
        request,
        'items/approved_items.html',
        {
            'items': items,
            'requested_item_ids': requested_item_ids
        }
    )



def lost_items(request):

    items = Item.objects.filter(
        item_type='lost',
        approval_status='approved',
        status='open'
    ).order_by('-created_at')

    return render(
        request,
        'items/approved_items.html',
        {'items': items, 'page_title': 'Lost Items'}
    )


def found_items(request):

    items = Item.objects.filter(
        item_type='found',
        approval_status='approved',
        status='open'
    ).order_by('-created_at')

    return render(
        request,
        'items/approved_items.html',
        {'items': items, 'page_title': 'Found Items'}
    )



@login_required(login_url='login')
def request_item(request, item_id):

    item = get_object_or_404(
        Item,
        id=item_id,
        approval_status='approved',
        status='open'
    )

    if item.reported_by == request.user:
        messages.warning(
            request,
            "You cannot request your own reported item."
        )
        return redirect('approved_items')

    if ItemRequest.objects.filter(
        item=item,
        requested_by=request.user
    ).exists():
        messages.info(
            request,
            "You have already submitted a request for this item."
        )
        return redirect('approved_items')

    if request.method == 'POST':
        form = ItemRequestForm(request.POST)

        if form.is_valid():
            item_request = form.save(commit=False)
            item_request.item = item
            item_request.requested_by = request.user
            item_request.save()

            messages.success(
                request,
                "Your request has been submitted successfully!"
            )

            return redirect('approved_items')
    else:
        form = ItemRequestForm()

    return render(
        request,
        'items/request_item.html',
        {
            'form': form,
            'item': item
        }
    )


@login_required(login_url='login')
def my_item_requests(request):

    requests = ItemRequest.objects.filter(
        item__reported_by=request.user
    ).select_related(
        'item', 'requested_by'
    ).order_by('-created_at')

    return render(
        request,
        'items/my_item_requests.html',
        {'requests': requests}
    )


@login_required(login_url='login')
@require_POST
def update_request_status(request, request_id):

    item_request = get_object_or_404(
        ItemRequest,
        id=request_id,
        item__reported_by=request.user
    )

    new_status = request.POST.get('status')

    if new_status in ['approved', 'rejected']:

        item_request.status = new_status
        item_request.save()

        if new_status == 'approved':

            item = item_request.item
            item.status = 'recovered'
            item.save()

            ItemRequest.objects.filter(
                item=item,
                status='pending'
            ).exclude(
                id=item_request.id
            ).update(status='rejected')

    return redirect('my_item_requests')


@login_required(login_url='login')
def my_submitted_requests(request):

    requests = ItemRequest.objects.filter(
        requested_by=request.user
    ).select_related(
        'item'
    ).order_by('-created_at')

    return render(
        request,
        'items/my_submitted_requests.html',
        {'requests': requests}
    )
