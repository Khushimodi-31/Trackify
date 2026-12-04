
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from items.models import Item
from django.contrib.auth.decorators import user_passes_test

def add_bootstrap_classes(form):
    for field in form.fields.values():
        field.widget.attrs.update({
            'class': 'form-control',
            'placeholder': field.label
        })


# User Registration
def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    add_bootstrap_classes(form)

    return render(request, 'accounts/register.html', {'form': form})


# User Login
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if user.is_staff:
                return redirect('/admin/')

            return redirect('home')
    else:
        form = AuthenticationForm()

    add_bootstrap_classes(form)

    return render(request, 'accounts/login.html', {'form': form})


# User Logout
def logout_view(request):
    if request.method == 'POST':
        logout(request)

    return redirect('home')

@login_required(login_url='login')
@user_passes_test(lambda user: not user.is_staff, login_url='login')
def dashboard_view(request):

    my_reports = Item.objects.filter(
        reported_by=request.user
    ).order_by('-created_at')

    context = {
        'my_reports': my_reports,
        'total_reports': my_reports.count(),
        'pending_reports': my_reports.filter(
            approval_status='pending'
        ).count(),
        'approved_reports': my_reports.filter(
            approval_status='approved'
        ).count(),
        'rejected_reports': my_reports.filter(
            approval_status='rejected'
        ).count(),
    }

    return render(request, 'accounts/dashboard.html', context)