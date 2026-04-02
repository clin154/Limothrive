from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('employee/create/', views.manager_create_employee, name='manager_create_employee'),
    # Custom admin tools (not conflicting with Django admin)
    path('admin-tools/create-manager/', views.admin_create_manager, name='admin_create_manager'),
    path('admin-tools/reset-password/<int:user_id>/', views.admin_reset_password, name='admin_reset_password'),
    
    # Task URLs
    path('tasks/', views.task_list, name='task_list'),
    path('task/<int:pk>/', views.task_detail, name='task_detail'),
    path('task/create/', views.create_task, name='create_task'),
    path('task/<int:pk>/update/', views.update_task, name='update_task'),
    path('task/<int:pk>/edit/', views.edit_task, name='edit_task'),
    path('task/<int:pk>/upload/', views.upload_task_attachment, name='upload_task_attachment'),  # New upload URL
    
    # Training URLs
    path('training/', views.training_list, name='training_list'),
    path('training/create/', views.create_training, name='create_training'),
    path('training/<int:pk>/complete/', views.complete_training, name='complete_training'),
    
    # Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_read, name='mark_all_read'),
    
    # Reports
    path('reports/employee/<int:employee_id>/', views.employee_report, name='employee_report'),
    path('reports/employee/<int:employee_id>/export/', views.export_report_csv, name='export_report_csv'),
]