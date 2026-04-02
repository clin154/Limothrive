from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import views as auth_views
from django.contrib.auth import login
from django.contrib.auth.forms import SetPasswordForm
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count, Avg, F
from django.http import JsonResponse, HttpResponse
import json
import csv
import random
from datetime import timedelta
from .models import User, EmployeeProfile, Task, TaskUpdate, TrainingModule, TrainingProgress, Notification, TaskAttachment
from .forms import TaskForm, TrainingModuleForm, RegistrationForm, ManagerCreateEmployeeForm, AdminCreateManagerForm, RememberMeAuthenticationForm, TaskAttachmentForm

# ---------- Public Home Page ----------
def home(request):
    """Public landing page for unauthenticated users."""
    # Get 3 random users (employees or managers) for testimonials
    users = list(User.objects.filter(role__in=['employee', 'manager']).order_by('?')[:3])

    # Predefined quotes for variety
    quotes = [
        "LimoThrive transformed how our team collaborates. Task assignments are crystal clear, and the real-time updates keep everyone on the same page.",
        "The training modules are a game-changer. My team has upskilled significantly, and the performance reports help me identify areas for improvement.",
        "As an employee, I love how easy it is to update my tasks and access training. The notifications keep me on track without being intrusive.",
        "This platform has made task management effortless. I can see exactly what needs to be done and when.",
        "The interface is intuitive and the support is great. Highly recommended for any team.",
        "Finally a tool that actually helps us stay productive. The performance insights are invaluable.",
    ]

    testimonials = []
    for i, user in enumerate(users):
        testimonials.append({
            'user': user,
            'quote': quotes[i % len(quotes)],  # cycle through quotes
        })

    # Real statistics
    tasks_completed = Task.objects.filter(status='completed').count()
    active_users = User.objects.filter(is_active=True).count()
    training_modules_count = TrainingModule.objects.count()
    satisfaction_rate = 98  # placeholder; can be replaced later

    context = {
        'testimonials': testimonials,
        'tasks_completed': tasks_completed,
        'active_users': active_users,
        'training_modules_count': training_modules_count,
        'satisfaction_rate': satisfaction_rate,
    }
    return render(request, 'core/home.html', context)

# ---------- Authentication ----------
class CustomLoginView(auth_views.LoginView):
    template_name = 'core/login.html'
    authentication_form = RememberMeAuthenticationForm
    next_page = 'dashboard'

    def form_valid(self, form):
        # Set session expiry based on "Remember me" checkbox
        remember_me = form.cleaned_data.get('remember_me')
        if remember_me:
            # Session lasts 2 weeks (default Django value)
            self.request.session.set_expiry(1209600)
        else:
            # Session expires when browser closes
            self.request.session.set_expiry(0)
        return super().form_valid(form)

def home_redirect(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')

# ---------- Registration ----------
def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'employee'
            user.save()

            manager = User.objects.filter(role='manager').first()
            if not manager:
                manager = User.objects.create_user(
                    username='default_manager',
                    email='manager@limothrive.com',
                    password='Manager@123',
                    role='manager',
                    first_name='Default',
                    last_name='Manager'
                )
                EmployeeProfile.objects.get_or_create(
                    user=manager,
                    defaults={'department': 'Management'}
                )
            EmployeeProfile.objects.create(
                user=user,
                manager=manager,
                department='Unassigned',
                hire_date=timezone.now().date()
            )
            Notification.objects.create(
                recipient=manager,
                message=f'New employee registered: {user.username}',
                link=f'/reports/employee/{user.id}/'
            )

            login(request, user)
            messages.success(request, 'Registration successful! Welcome to LimoThrive.')
            return redirect('dashboard')
    else:
        form = RegistrationForm()
    return render(request, 'core/register.html', {'form': form})

# ---------- Manager Create Employee ----------
@login_required
def manager_create_employee(request):
    if request.user.role not in ['manager', 'admin']:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = ManagerCreateEmployeeForm(request.POST)
        if form.is_valid():
            user = form.save()
            EmployeeProfile.objects.create(user=user, manager=request.user)
            messages.success(request, f'Employee {user.username} created successfully.')
            return redirect('employee_report', employee_id=user.id)
    else:
        form = ManagerCreateEmployeeForm()
    return render(request, 'core/manager_create_employee.html', {'form': form})

# ---------- Admin Create Manager ----------
@login_required
def admin_create_manager(request):
    if not request.user.is_superuser and request.user.role != 'admin':
        messages.error(request, 'Permission denied. Only admins can create managers.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = AdminCreateManagerForm(request.POST)
        if form.is_valid():
            user = form.save()
            EmployeeProfile.objects.create(user=user, department='Management')
            messages.success(request, f'Manager {user.username} created successfully.')
            return redirect('dashboard')
    else:
        form = AdminCreateManagerForm()
    return render(request, 'core/admin_create_manager.html', {'form': form})

# ---------- Admin Reset Password ----------
@login_required
def admin_reset_password(request, user_id):
    if not request.user.is_superuser and request.user.role != 'admin':
        messages.error(request, 'Permission denied.')
        return redirect('dashboard')

    target_user = get_object_or_404(User, id=user_id)
    if target_user.is_superuser:
        messages.error(request, 'Cannot reset password for superusers.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = SetPasswordForm(user=target_user, data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Password for {target_user.username} has been reset.')
            return redirect('dashboard')
    else:
        form = SetPasswordForm(user=target_user)

    return render(request, 'core/admin_reset_password.html', {
        'form': form,
        'target_user': target_user
    })

# ---------- Dashboard ----------
@login_required
def dashboard(request):
    user = request.user
    if user.is_superuser:
        return render(request, 'core/dashboard_admin.html', get_admin_dashboard_context(user))
    if user.role == 'manager':
        return render(request, 'core/dashboard_manager.html', get_manager_dashboard_context(user))
    elif user.role == 'employee':
        return render(request, 'core/dashboard_employee.html', get_employee_dashboard_context(user))
    elif user.role == 'admin':
        return render(request, 'core/dashboard_admin.html', get_admin_dashboard_context(user))
    else:
        return redirect('login')

def get_manager_dashboard_context(user):
    employees = User.objects.filter(role='employee', employee_profile__manager=user)
    tasks = Task.objects.filter(assigned_to__in=employees)
    pending_tasks = tasks.filter(status='pending').count()
    in_progress_tasks = tasks.filter(status='in_progress').count()
    completed_tasks = tasks.filter(status='completed').count()
    overdue_tasks = tasks.filter(status__in=['pending','in_progress'], due_date__lt=timezone.now()).count()
    
    recent_tasks = tasks.order_by('-created_at')[:5]
    recent_activity = TaskUpdate.objects.filter(
        task__assigned_to__in=employees
    ).select_related('user', 'task').order_by('-created_at')[:10]

    team_summary = []
    for emp in employees:
        emp_tasks = Task.objects.filter(assigned_to=emp)
        team_summary.append({
            'employee': emp,
            'pending': emp_tasks.filter(status='pending').count(),
            'in_progress': emp_tasks.filter(status='in_progress').count(),
            'completed': emp_tasks.filter(status='completed').count(),
            'overdue': emp_tasks.filter(status='overdue').count(),
        })

    upcoming = tasks.filter(
        due_date__gte=timezone.now(),
        due_date__lte=timezone.now() + timedelta(days=7),
        status__in=['pending', 'in_progress']
    ).order_by('due_date')[:5]

    chart_labels = ['Pending', 'In Progress', 'Completed', 'Overdue']
    chart_data = [pending_tasks, in_progress_tasks, completed_tasks, overdue_tasks]

    all_employees = User.objects.filter(role='employee')
    all_tasks = Task.objects.filter(assigned_to__in=all_employees).select_related('assigned_to', 'assigned_by')

    return {
        'employees': employees,
        'tasks': tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'overdue_tasks': overdue_tasks,
        'recent_tasks': recent_tasks,
        'recent_activity': recent_activity,
        'team_summary': team_summary,
        'upcoming_deadlines': upcoming,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
        'all_employees': all_employees,
        'all_tasks': all_tasks,
    }

def get_employee_dashboard_context(user):
    tasks = Task.objects.filter(assigned_to=user)
    pending_tasks = tasks.filter(status='pending').count()
    in_progress_tasks = tasks.filter(status='in_progress').count()
    completed_tasks = tasks.filter(status='completed').count()
    overdue_tasks = tasks.filter(status__in=['pending','in_progress'], due_date__lt=timezone.now()).count()
    
    upcoming_tasks = tasks.filter(status__in=['pending','in_progress'], due_date__gte=timezone.now()).order_by('due_date')[:5]
    training_modules = TrainingModule.objects.filter(assigned_to=user)
    training_progress = TrainingProgress.objects.filter(user=user)

    task_updates = TaskUpdate.objects.filter(user=user).select_related('task').order_by('-created_at')[:5]
    training_completions = TrainingProgress.objects.filter(
        user=user, completed=True
    ).select_related('module').order_by('-completed_at')[:3]

    chart_labels = ['Pending', 'In Progress', 'Completed', 'Overdue']
    chart_data = [pending_tasks, in_progress_tasks, completed_tasks, overdue_tasks]

    recent_notifications = user.notifications.filter(is_read=False).order_by('-created_at')[:5]
    completed_ids = TrainingProgress.objects.filter(
        user=user, completed=True
    ).values_list('module_id', flat=True)

    return {
        'tasks': tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'overdue_tasks': overdue_tasks,
        'upcoming_tasks': upcoming_tasks,
        'training_modules': training_modules,
        'training_progress': training_progress,
        'task_updates': task_updates,
        'training_completions': training_completions,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
        'recent_notifications': recent_notifications,
        'completed_ids': list(completed_ids),
    }

def get_admin_dashboard_context(user):
    total_users = User.objects.count()
    total_managers = User.objects.filter(role='manager').count()
    total_employees = User.objects.filter(role='employee').count()
    total_tasks = Task.objects.count()
    manageable_users = User.objects.filter(role__in=['employee', 'manager']).order_by('role', 'username')
    return {
        'total_users': total_users,
        'total_managers': total_managers,
        'total_employees': total_employees,
        'total_tasks': total_tasks,
        'manageable_users': manageable_users,
    }

# ---------- Task Management ----------
@login_required
def task_list(request):
    if request.user.role == 'manager':
        employees = User.objects.filter(role='employee', employee_profile__manager=request.user)
        tasks = Task.objects.filter(assigned_to__in=employees)
    elif request.user.role == 'employee':
        tasks = Task.objects.filter(assigned_to=request.user)
    else:
        tasks = Task.objects.all()
    
    status = request.GET.get('status')
    if status:
        tasks = tasks.filter(status=status)
    
    return render(request, 'core/task_list.html', {'tasks': tasks})

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.user.role == 'employee' and task.assigned_to != request.user:
        messages.error(request, 'You do not have permission to view this task.')
        return redirect('dashboard')
    if request.user.role == 'manager' and task.assigned_to.employee_profile.manager != request.user:
        messages.error(request, 'You do not have permission to view this task.')
        return redirect('dashboard')
    
    updates = task.updates.all().order_by('-created_at')
    attachments = task.attachments.all().order_by('-uploaded_at')
    return render(request, 'core/task_detail.html', {'task': task, 'updates': updates, 'attachments': attachments})

@login_required
def create_task(request):
    if request.user.role not in ['manager', 'admin']:
        messages.error(request, 'Only managers and admins can create tasks.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.assigned_by = request.user
            task.save()
            Notification.objects.create(
                recipient=task.assigned_to,
                message=f'New task assigned: {task.title}',
                link=f'/task/{task.id}/'
            )
            messages.success(request, 'Task created successfully.')
            return redirect('task_detail', pk=task.id)
    else:
        form = TaskForm(user=request.user)
    return render(request, 'core/task_form.html', {'form': form, 'title': 'Create Task'})

@login_required
def edit_task(request, pk):
    """Allow managers to edit task details (including extending due date)."""
    task = get_object_or_404(Task, pk=pk)
    # Permission checks
    if request.user.role == 'employee' and task.assigned_to != request.user:
        messages.error(request, 'You do not have permission to edit this task.')
        return redirect('dashboard')
    if request.user.role == 'manager' and task.assigned_to.employee_profile.manager != request.user:
        messages.error(request, 'You do not have permission to edit this task.')
        return redirect('dashboard')
    # Admins and superusers can edit any task

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Task updated successfully.')
            return redirect('task_detail', pk=task.id)
    else:
        form = TaskForm(instance=task, user=request.user)
    return render(request, 'core/task_form.html', {'form': form, 'title': 'Edit Task'})

@login_required
def update_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.user.role == 'employee' and task.assigned_to != request.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        data = json.loads(request.body)
        new_status = data.get('status')
        comment = data.get('comment', '')
        
        old_status = task.status
        if new_status and new_status != old_status:
            task.status = new_status
            task.save()
            TaskUpdate.objects.create(
                task=task,
                user=request.user,
                comment=comment,
                status_change=new_status
            )
            if task.assigned_by:
                Notification.objects.create(
                    recipient=task.assigned_by,
                    message=f'Task "{task.title}" updated to {new_status} by {request.user.username}',
                    link=f'/task/{task.id}/'
                )
            return JsonResponse({'success': True, 'new_status': new_status})
        return JsonResponse({'success': False, 'error': 'No status change'})
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def upload_task_attachment(request, pk):
    """Upload a file attachment for a task."""
    task = get_object_or_404(Task, pk=pk)
    # Permission: only assigned employee, their manager, or admin
    if not (request.user == task.assigned_to or
            (request.user.role == 'manager' and task.assigned_to.employee_profile.manager == request.user) or
            request.user.role in ['admin', 'superuser']):
        messages.error(request, 'You do not have permission to upload files to this task.')
        return redirect('task_detail', pk=task.id)

    if request.method == 'POST':
        form = TaskAttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            attachment = form.save(commit=False)
            attachment.task = task
            attachment.uploaded_by = request.user
            attachment.save()
            messages.success(request, 'File uploaded successfully.')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        # Not allowed via GET
        return redirect('task_detail', pk=task.id)
    return redirect('task_detail', pk=task.id)

# ---------- Training Modules ----------
@login_required
def training_list(request):
    if request.user.role == 'manager':
        modules = TrainingModule.objects.filter(created_by=request.user)
        return render(request, 'core/training_list.html', {'modules': modules})
    
    elif request.user.role == 'employee':
        modules = request.user.training_modules.all()
        completed_ids = TrainingProgress.objects.filter(
            user=request.user, completed=True
        ).values_list('module_id', flat=True)
        return render(request, 'core/training_list.html', {
            'modules': modules,
            'completed_ids': list(completed_ids)
        })
    
    else:
        modules = TrainingModule.objects.all()
        return render(request, 'core/training_list.html', {'modules': modules})

@login_required
def create_training(request):
    if request.user.role not in ['manager', 'admin']:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = TrainingModuleForm(request.POST)
        if form.is_valid():
            module = form.save(commit=False)
            module.created_by = request.user
            module.save()
            form.save_m2m()
            for user in module.assigned_to.all():
                Notification.objects.create(
                    recipient=user,
                    message=f'New training module assigned: {module.title}',
                    link=f'/training/'
                )
            messages.success(request, 'Training module created.')
            return redirect('training_list')
    else:
        form = TrainingModuleForm()
    return render(request, 'core/training_form.html', {'form': form, 'title': 'Create Training Module'})

@login_required
def complete_training(request, pk):
    if request.user.role != 'employee':
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    module = get_object_or_404(TrainingModule, pk=pk)
    if request.user not in module.assigned_to.all():
        return JsonResponse({'error': 'Module not assigned'}, status=403)
    
    if request.method == 'POST':
        progress, created = TrainingProgress.objects.get_or_create(user=request.user, module=module)
        if not progress.completed:
            progress.completed = True
            progress.completed_at = timezone.now()
            progress.save()
            Notification.objects.create(
                recipient=module.created_by,
                message=f'{request.user.username} completed training: {module.title}',
                link=f'/training/'
            )
            return JsonResponse({'success': True})
        return JsonResponse({'success': False, 'error': 'Already completed'})
    return JsonResponse({'error': 'Invalid method'}, status=400)

# ---------- Notifications ----------
@login_required
def notifications(request):
    notifs = request.user.notifications.all().order_by('-created_at')
    unread_count = notifs.filter(is_read=False).count()
    return render(request, 'core/notifications.html', {'notifications': notifs, 'unread_count': unread_count})

@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notif.is_read = True
    notif.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    return redirect('notifications')

@login_required
def mark_all_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect('notifications')

# ---------- Reports ----------
@login_required
def employee_report(request, employee_id):
    if request.user.role not in ['manager', 'admin'] and request.user.id != employee_id:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard')
    
    employee = get_object_or_404(User, pk=employee_id, role='employee')
    tasks = Task.objects.filter(assigned_to=employee)
    
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='completed').count()
    overdue_tasks = tasks.filter(status__in=['pending','in_progress'], due_date__lt=timezone.now()).count()
    on_time_completion = tasks.filter(status='completed', due_date__gte=F('updated_at')).count()
    
    last_30_days = timezone.now() - timezone.timedelta(days=30)
    recent_completions = tasks.filter(status='completed', updated_at__gte=last_30_days).count()
    
    trainings = TrainingModule.objects.filter(assigned_to=employee)
    completed_trainings = TrainingProgress.objects.filter(user=employee, completed=True).count()
    total_trainings = trainings.count()
    
    context = {
        'employee': employee,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'overdue_tasks': overdue_tasks,
        'on_time_completion': on_time_completion,
        'recent_completions': recent_completions,
        'completed_trainings': completed_trainings,
        'total_trainings': total_trainings,
        'tasks': tasks,
    }
    return render(request, 'core/employee_report.html', context)

@login_required
def export_report_csv(request, employee_id):
    if request.user.role not in ['manager', 'admin']:
        return HttpResponse('Permission denied', status=403)
    
    employee = get_object_or_404(User, pk=employee_id, role='employee')
    tasks = Task.objects.filter(assigned_to=employee).order_by('-created_at')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{employee.username}_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Title', 'Status', 'Priority', 'Due Date', 'Created At', 'Completed At'])
    for task in tasks:
        completed_at = task.updated_at if task.status == 'completed' else ''
        writer.writerow([task.title, task.status, task.priority, task.due_date, task.created_at, completed_at])
    
    return response