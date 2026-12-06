
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import user_passes_test

from .forms import ItemForm, ItemRequestForm
from .models import Item, ItemRequest, PotentialMatch, Notification
from .ai_matching import find_potential_matches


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
        form = ItemRequestForm(
            request.POST,
            request.FILES
        )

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

    if item_request.status not in ['pending', 'rejected']:
        messages.warning(
            request,
            "This request has already been reviewed."
        )
        return redirect('my_item_requests')

    new_status = request.POST.get('status')

    if new_status not in ['approved', 'rejected']:
        messages.error(request, "Invalid request status.")
        return redirect('my_item_requests')

    item = item_request.item

    if new_status == 'approved':

        if item.status != 'open':
            messages.error(
                request,
                "This item is no longer available for approval."
            )
            return redirect('my_item_requests')

        if ItemRequest.objects.filter(
            item=item,
            status='approved'
        ).exclude(id=item_request.id).exists():
            messages.error(
                request,
                "Another request for this item has already been approved."
            )
            return redirect('my_item_requests')

        item.status = 'recovered'
        item.save()

        ItemRequest.objects.filter(
            item=item,
            status='pending'
        ).exclude(
            id=item_request.id
        ).update(status='rejected')

        messages.success(
            request,
            "Request approved! Item marked as recovered."
        )

    else:
        messages.success(
            request,
            "Item request rejected successfully."
        )

    item_request.status = new_status
    item_request.save()

    requester = item_request.requested_by
    found_reporter = item.reported_by

    # Notify the Claimant
    if not requester.is_staff and not requester.is_superuser:
        Notification.objects.create(
        user=requester,
        item_request=item_request,
        message=(
            f"Claim {new_status.capitalize()}! Your claim for "
            f"'{item.title}' (Item #{item.id}) has been "
            f"{new_status} by the Found Item Reporter."
            if new_status == 'approved'
            else
            f"Claim Rejected! Your claim for "
            f"'{item.title}' (Item #{item.id}) has been rejected "
            f"by the Found Item Reporter."
        )
    )

    # Notify the Found Item Reporter
    if not found_reporter.is_staff and not found_reporter.is_superuser:
        Notification.objects.create(
        user=found_reporter,
        item_request=item_request,
        message=(
            f"Claim Approved! Your found item '{item.title}' "
            f"(Item #{item.id}) has received an approved claim from "
            f"{requester.username}. Please review contact-sharing consent."
            if new_status == 'approved'
            else
            f"Claim Rejected! The claim submitted by "
            f"{requester.username} for your found item "
            f"'{item.title}' (Item #{item.id}) has been rejected."
        )
    )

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



@login_required(login_url='login')
def my_notifications(request):

    # Mark all notifications as read when page is opened
    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)

    notifications = Notification.objects.filter(
        user=request.user
    ).select_related(
        'match',
        'item_request'
    ).order_by('-created_at')

    return render(
        request,
        'items/my_notifications.html',
        {'notifications': notifications}
    )




@login_required(login_url='login')
def match_details(request, match_id):

    match = get_object_or_404(
        PotentialMatch.objects.select_related(
            'lost_item',
            'found_item',
            'lost_item__reported_by',
            'found_item__reported_by'
        ),
        id=match_id
    )

    # Only the two item reporters can view this match
    if request.user not in [
        match.lost_item.reported_by,
        match.found_item.reported_by
    ]:
        messages.error(
            request,
            "You are not authorized to view this match."
        )
        return redirect('approved_items')

    contacts_shared = (
        match.status == 'confirmed'
        and match.lost_contact_consent
        and match.found_contact_consent
    )

    lost_profile = None
    found_profile = None

    if contacts_shared:
        lost_profile = getattr(
            match.lost_item.reported_by,
            'profile',
            None
        )

        found_profile = getattr(
            match.found_item.reported_by,
            'profile',
            None
        )

    context = {
        'match': match,
        'contacts_shared': contacts_shared,
        'lost_profile': lost_profile,
        'found_profile': found_profile,
    }

    return render(
        request,
        'items/match_details.html',
        context
    )




@login_required(login_url='login')
@require_POST
def update_match_status(request, match_id):
    match = get_object_or_404(PotentialMatch, id=match_id)

    lost_user = match.lost_item.reported_by
    found_user = match.found_item.reported_by

    if request.user not in [lost_user, found_user]:
        messages.error(request, "You are not authorized to update this match.")
        return redirect('approved_items')

    if match.status != 'pending':
        messages.warning(request, "This match has already been reviewed.")
        return redirect('match_details', match_id=match.id)

    action = request.POST.get('action')

    other_user = found_user if request.user == lost_user else lost_user

    if action == 'reject':
        match.status = 'rejected'
        match.save()

        if not other_user.is_staff and not other_user.is_superuser:
            Notification.objects.create(
                user=other_user,
                match=match,
                message=(
                    f"Potential match for Lost Item #{match.lost_item.id} "
                    f"and Found Item #{match.found_item.id} was rejected."
                )
            )

        messages.success(request, "You have rejected this match.")

    elif action == 'confirm':

        if request.user == lost_user:
            if match.lost_confirmed:
                messages.info(request, "You have already confirmed this match.")
                return redirect('match_details', match_id=match.id)

            match.lost_confirmed = True

        else:
            if match.found_confirmed:
                messages.info(request, "You have already confirmed this match.")
                return redirect('match_details', match_id=match.id)

            match.found_confirmed = True

        if match.lost_confirmed and match.found_confirmed:
            match.status = 'confirmed'
            match.save()

            for user in [lost_user, found_user]:
                if not user.is_staff and not user.is_superuser:
                    Notification.objects.create(
                        user=user,
                        match=match,
                        message=(
                            f"Match confirmed! Lost Item #{match.lost_item.id} "
                            f"({match.lost_item.title}) and Found Item "
                            f"#{match.found_item.id} ({match.found_item.title}) "
                            f"have been confirmed by both users."
                        )
                    )

            messages.success(request, "Both users confirmed the match!")

        else:
            match.save()

            if not other_user.is_staff and not other_user.is_superuser:
                Notification.objects.create(
                    user=other_user,
                    match=match,
                    message=(
                        f"Confirmation needed! The other user has confirmed "
                        f"the match between Lost Item #{match.lost_item.id} "
                        f"and Found Item #{match.found_item.id}. "
                        f"Please review and confirm or reject it."
                    )
                )

            messages.success(
                request,
                "Your confirmation has been recorded. Waiting for the other user."
            )

    else:
        messages.error(request, "Invalid action.")

    return redirect('match_details', match_id=match.id)



@login_required(login_url='login')
@require_POST
def update_contact_consent(request, match_id):
    match = get_object_or_404(PotentialMatch, id=match_id)

    if match.status != 'confirmed':
        messages.error(
            request,
            "Contact sharing is available only after match confirmation."
        )
        return redirect('match_details', match_id=match.id)

    if request.user == match.lost_item.reported_by:
        match.lost_contact_consent = True

    elif request.user == match.found_item.reported_by:
        match.found_contact_consent = True

    else:
        messages.error(request, "You are not authorized to share contact details.")
        return redirect('approved_items')

    match.save()

    messages.success(
        request,
        "Your contact-sharing consent has been recorded."
    )

    return redirect('match_details', match_id=match.id)



@login_required(login_url='login')
@require_POST
def update_request_contact_consent(request, request_id):

    item_request = get_object_or_404(
        ItemRequest,
        id=request_id
    )

    if item_request.status != 'approved':
        messages.error(
            request,
            "Contact sharing is available only after request approval."
        )
        return redirect('my_submitted_requests')

    if request.user == item_request.requested_by:
        item_request.requester_contact_consent = True

    elif request.user == item_request.item.reported_by:
        item_request.owner_contact_consent = True

    else:
        messages.error(
            request,
            "You are not authorized to share contact details."
        )
        return redirect('approved_items')

    item_request.save()

    messages.success(
        request,
        "Your contact-sharing consent has been recorded."
    )

    return redirect(
        'request_contact_details',
        request_id=item_request.id
    )


@login_required(login_url='login')
def request_contact_details(request, request_id):

    item_request = get_object_or_404(
        ItemRequest.objects.select_related(
            'item',
            'item__reported_by',
            'requested_by'
        ),
        id=request_id
    )

    owner = item_request.item.reported_by
    requester = item_request.requested_by

    if request.user not in [owner, requester]:
        messages.error(
            request,
            "You are not authorized to view these details."
        )
        return redirect('approved_items')

    contacts_shared = (
        item_request.status == 'approved'
        and item_request.owner_contact_consent
        and item_request.requester_contact_consent
    )

    owner_profile = None
    requester_profile = None

    if contacts_shared:
        owner_profile = getattr(owner, 'profile', None)
        requester_profile = getattr(requester, 'profile', None)

    context = {
        'item_request': item_request,
        'contacts_shared': contacts_shared,
        'owner_profile': owner_profile,
        'requester_profile': requester_profile,
    }

    return render(
        request,
        'items/request_contact_details.html',
        context
    )


@login_required(login_url='login')
@user_passes_test(lambda user: user.is_staff, login_url='login')
@require_POST
def admin_delete_item(request, item_id):

    item = get_object_or_404(Item, id=item_id)

    # Protect recovered items and approved claims
    if item.status == 'recovered' or ItemRequest.objects.filter(
        item=item,
        status='approved'
    ).exists():
        messages.error(
            request,
            "This item cannot be deleted because it has an approved claim."
        )
        return redirect('admin_dashboard')

    # Protect confirmed AI matches
    if (
        PotentialMatch.objects.filter(
            lost_item=item,
            status='confirmed'
        ).exists()
        or PotentialMatch.objects.filter(
            found_item=item,
            status='confirmed'
        ).exists()
    ):
        messages.error(
            request,
            "This item cannot be deleted because its match is confirmed."
        )
        return redirect('admin_dashboard')

    # Delete related notifications
    Notification.objects.filter(
        item_request__item=item
    ).delete()

    Notification.objects.filter(
        match__lost_item=item
    ).delete()

    Notification.objects.filter(
        match__found_item=item
    ).delete()

    # Delete uploaded image
    if item.image:
        item.image.delete(save=False)

    item.delete()

    messages.success(
        request,
        "Item report deleted successfully."
    )

    return redirect('admin_dashboard')


@login_required(login_url='login')
@user_passes_test(lambda user: user.is_staff, login_url='login')
@require_POST
def update_item_approval(request, item_id):

    item = get_object_or_404(Item, id=item_id)

    new_status = request.POST.get('approval_status')

    if item.approval_status != 'pending':
        messages.warning(
            request,
            "This report has already been reviewed."
        )

    elif new_status in ['approved', 'rejected']:
        item.approval_status = new_status
        item.save()

        if new_status == 'approved':

            find_potential_matches(item)

            messages.success(
                request,
                "Item report approved successfully!"
            )

        else:
            messages.success(
                request,
                "Item report rejected successfully!"
            )

    return redirect('admin_dashboard')


@login_required(login_url='login')
@require_POST
def delete_item(request, item_id):

    item = get_object_or_404(
        Item,
        id=item_id,
        reported_by=request.user
    )

    # Protect approved claims and recovered items
    if item.status == 'recovered' or ItemRequest.objects.filter(
        item=item,
        status='approved'
    ).exists():
        messages.error(
            request,
            "This item cannot be deleted because it has an approved claim."
        )
        return redirect('dashboard')

    # Protect confirmed AI matches
    if (
        PotentialMatch.objects.filter(
            lost_item=item,
            status='confirmed'
        ).exists()
        or PotentialMatch.objects.filter(
            found_item=item,
            status='confirmed'
        ).exists()
    ):
        messages.error(
            request,
            "This item cannot be deleted because its match is confirmed."
        )
        return redirect('dashboard')

    # Delete related notifications
    Notification.objects.filter(
        item_request__item=item
    ).delete()

    Notification.objects.filter(
        match__lost_item=item
    ).delete()

    Notification.objects.filter(
        match__found_item=item
    ).delete()

    # Delete uploaded image
    if item.image:
        item.image.delete(save=False)

    item.delete()

    messages.success(
        request,
        "Your item report has been deleted successfully."
    )

    return redirect('dashboard')



@login_required(login_url='login')
@require_POST
def mark_match_recovered(request, match_id):

    match = get_object_or_404(
        PotentialMatch.objects.select_related(
            'lost_item',
            'found_item'
        ),
        id=match_id
    )

    # Only the Lost Item reporter can mark it as recovered
    if request.user != match.lost_item.reported_by:
        messages.error(
            request,
            "Only the Lost Item reporter can mark this item as recovered."
        )
        return redirect('match_details', match_id=match.id)

    # Match must be confirmed
    if match.status != 'confirmed':
        messages.error(
            request,
            "The match must be confirmed before marking it as recovered."
        )
        return redirect('match_details', match_id=match.id)

    # Both users must agree to contact sharing
    if not (
        match.lost_contact_consent
        and match.found_contact_consent
    ):
        messages.error(
            request,
            "Both users must agree to contact sharing first."
        )
        return redirect('match_details', match_id=match.id)

    if (
        match.lost_item.status == 'recovered'
        and match.found_item.status == 'recovered'
    ):
        messages.info(
            request,
            "These items have already been marked as recovered."
        )
        return redirect('match_details', match_id=match.id)

    match.lost_item.status = 'recovered'
    match.lost_item.save()

    match.found_item.status = 'recovered'
    match.found_item.save()

    found_user = match.found_item.reported_by

    if not found_user.is_staff and not found_user.is_superuser:
        Notification.objects.create(
            user=found_user,
            match=match,
            message=(
                f"Item Recovered! The Lost Item reporter has marked "
                f"'{match.lost_item.title}' as recovered. "
                f"The matching Found Item '{match.found_item.title}' "
                f"is now marked as recovered too."
            )
        )

    messages.success(
        request,
        "Successfully marked both items as recovered!"
    )

    return redirect('match_details', match_id=match.id)
