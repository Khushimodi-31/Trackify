
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import ItemForm
from .models import Item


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

    return render(
        request,
        'items/approved_items.html',
        {'items': items}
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