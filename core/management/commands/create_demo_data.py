import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from core.models import User, EmployeeProfile, Task, TrainingModule, TrainingProgress, Notification

class Command(BaseCommand):
    help = 'Creates rich demo data for LimoThrive with department‑specific tasks'

    def handle(self, *args, **options):
        self.stdout.write('🌱 Seeding LimoThrive with rich demo data...')

        # ---------- Create Admin ----------
        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@limothrive.com',
                'role': 'admin',
                'password': make_password('Admin@123'),
                'is_staff': True,
                'is_superuser': True,
                'first_name': 'System',
                'last_name': 'Administrator'
            }
        )
        self.stdout.write(self.style.SUCCESS('✓ Admin created (admin / Admin@123)'))

        # ---------- Create Managers (one per department) ----------
        managers_data = [
            {'username': 'alice', 'first': 'Alice', 'last': 'Johnson', 'dept': 'Engineering'},
            {'username': 'bob', 'first': 'Bob', 'last': 'Smith', 'dept': 'Marketing'},
            {'username': 'carol', 'first': 'Carol', 'last': 'Williams', 'dept': 'Sales'},
            {'username': 'david', 'first': 'David', 'last': 'Brown', 'dept': 'HR'},
            {'username': 'eve', 'first': 'Eve', 'last': 'Davis', 'dept': 'Operations'},
        ]
        managers = []
        for m in managers_data:
            user, created = User.objects.get_or_create(
                username=m['username'],
                defaults={
                    'email': f"{m['username']}@limothrive.com",
                    'role': 'manager',
                    'password': make_password('Manager@123'),
                    'first_name': m['first'],
                    'last_name': m['last'],
                }
            )
            if created:
                self.stdout.write(f'✓ Manager {m["username"]} created (password: Manager@123)')
            managers.append(user)

            # Create/update manager profile
            profile, _ = EmployeeProfile.objects.get_or_create(user=user)
            profile.department = m['dept']
            profile.save()

        # ---------- Department mapping for employees ----------
        dept_employees = {
            'Engineering': ['frank', 'grace', 'henry'],
            'Marketing': ['ivy', 'jack'],
            'Sales': ['karen', 'leo'],
            'HR': ['mia', 'noah'],
            'Operations': ['olivia', 'paul'],
        }

        all_employees = []
        for dept, usernames in dept_employees.items():
            # Find manager for this department
            manager = next(m for m in managers if m.employee_profile.department == dept)
            for username in usernames:
                first = username.capitalize()
                last = 'Employee'
                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={
                        'email': f"{username}@limothrive.com",
                        'role': 'employee',
                        'password': make_password('Employee@123'),
                        'first_name': first,
                        'last_name': last,
                    }
                )
                if created:
                    self.stdout.write(f'✓ Employee {username} created (password: Employee@123)')
                all_employees.append(user)

                # Create employee profile
                profile, _ = EmployeeProfile.objects.get_or_create(user=user)
                profile.manager = manager
                profile.department = dept
                profile.phone = f'+1-555-{random.randint(100,999)}-{random.randint(1000,9999)}'
                profile.hire_date = timezone.now().date() - timedelta(days=random.randint(30, 730))
                profile.save()

        task_templates = {
            'Engineering': [
                ('Design database schema for new feature', 'Create ER diagrams and define tables for the upcoming reporting module.', 'high'),
                ('Fix login bug (#1423)', 'Users are unable to log in after password reset. Investigate session handling.', 'high'),
                ('Implement CI/CD pipeline', 'Set up GitHub Actions for automated testing and deployment to staging.', 'medium'),
                ('Code review: authentication module', 'Review pull request #45 and provide feedback by EOD.', 'medium'),
                ('Update API documentation', 'Document new endpoints for the reporting service in Swagger.', 'low'),
                ('Optimize database queries', 'Profile slow queries and add indexes where needed.', 'medium'),
                ('Write unit tests for task module', 'Achieve 80% code coverage for the new task assignment feature.', 'medium'),
                ('Refactor legacy code', 'Clean up the old profile controller and move to class‑based views.', 'low'),
                ('Investigate memory leak', 'Use profiling tools to identify cause of high memory usage in production.', 'high'),
                ('Create Dockerfile for development', 'Containerize the app for easier onboarding.', 'low'),
            ],
            'Marketing': [
                ('Draft blog post about product launch', 'Write 800‑word article highlighting new features. Include quotes from beta testers.', 'high'),
                ('Design social media graphics', 'Create 5 image assets for LinkedIn and Twitter campaigns about upcoming webinar.', 'medium'),
                ('Analyze Q2 campaign metrics', 'Pull data from Google Analytics and prepare a slide deck for leadership.', 'high'),
                ('Plan email newsletter', 'Outline content for June newsletter: product updates, case study, event invite.', 'medium'),
                ('Coordinate with PR agency', 'Schedule a call to discuss press release for funding announcement.', 'medium'),
                ('Update website copy', 'Refresh homepage and features page with new messaging.', 'low'),
                ('Create case study', 'Interview a happy customer and write a 2‑page PDF.', 'medium'),
                ('SEO audit', 'Review site structure and keywords; provide recommendations.', 'low'),
                ('Set up Google Tag Manager', 'Ensure all marketing tags are properly managed.', 'medium'),
                ('Prepare slide deck for conference', 'Create presentation for upcoming industry event.', 'high'),
            ],
            'Sales': [
                ('Follow up with lead: Acme Corp', 'Send personalized email to VP of Engineering. Attach case study.', 'high'),
                ('Prepare demo for prospect', 'Customize demo environment for a potential client in healthcare.', 'high'),
                ('Update CRM records', 'Clean up duplicate entries; ensure opportunities have correct stage tags.', 'medium'),
                ('Create proposal for XYZ Inc.', 'Draft 5‑page proposal including pricing, implementation plan, and success metrics.', 'high'),
                ('Attend sales training webinar', 'Register and attend "Consultative Selling Techniques" on Thursday.', 'low'),
                ('Call 5 cold leads', 'Reach out to prospects from the recent trade show list.', 'medium'),
                ('Send follow‑up emails', 'Email all webinar attendees with a thank‑you and next steps.', 'medium'),
                ('Update sales deck', 'Revise presentation with new customer logos and ROI data.', 'low'),
                ('Prepare for quarterly review', 'Compile personal sales stats and wins for the leadership meeting.', 'medium'),
                ('Research competitor pricing', 'Document competitors\' pricing models and feature comparisons.', 'low'),
            ],
            'HR': [
                ('Schedule new hire orientation', 'Book conference room and prepare onboarding materials for next Monday.', 'high'),
                ('Update employee handbook', 'Add new remote work policy and diversity statement.', 'medium'),
                ('Organize team‑building event', 'Plan virtual escape room activity for the end of the month.', 'low'),
                ('Send out engagement survey', 'Create and distribute anonymous survey to all employees.', 'medium'),
                ('Review time‑off requests', 'Approve or flag pending vacation requests for the next two weeks.', 'high'),
                ('Prepare training on new software', 'Create a short video tutorial for the new expense tool.', 'low'),
                ('Conduct exit interview', 'Meet with departing employee and document feedback.', 'medium'),
                ('Update org chart', 'Reflect recent promotions and new hires in company‑wide chart.', 'low'),
                ('Plan annual retreat', 'Research venues and propose budget for next year\'s retreat.', 'low'),
                ('Review performance review cycle', 'Send reminders to managers about upcoming reviews.', 'medium'),
            ],
            'Operations': [
                ('Order office supplies', 'Restock printer paper, pens, and snacks for the break room.', 'low'),
                ('Renew software licenses', 'Ensure all team licenses for Adobe, Slack, etc. are renewed.', 'high'),
                ('Prepare board meeting materials', 'Compile quarterly reports and slide deck for the board.', 'high'),
                ('Update company wiki', 'Add documentation about new hire procedures.', 'medium'),
                ('Schedule maintenance window', 'Plan server upgrade for Saturday 2 AM and notify all users.', 'high'),
                ('Review insurance policies', 'Check that all policies are current and file any claims.', 'medium'),
                ('Organize digital files', 'Clean up shared drive and archive old projects.', 'low'),
                ('Create monthly expense report', 'Compile receipts and submit to finance.', 'medium'),
                ('Test disaster recovery plan', 'Run a simulation of database restore and verify backups.', 'high'),
                ('Update emergency contact list', 'Ensure all employees have provided current emergency info.', 'low'),
            ],
        }

        # ---------- Assign tasks to employees based on department ----------
        statuses = ['pending', 'in_progress', 'completed', 'overdue']
        for emp in all_employees:
            dept = emp.employee_profile.department
            templates = task_templates.get(dept, [])
            if not templates:
                continue
            # Each employee gets 3–6 tasks
            num_tasks = random.randint(3, 6)
            selected = random.sample(templates, min(num_tasks, len(templates)))
            for title, desc, priority in selected:
                # Make title unique per employee by appending a counter or using get_or_create
                due_days = random.randint(-10, 20)
                due_date = timezone.now() + timedelta(days=due_days)
                status = random.choice(statuses)
                if due_date < timezone.now() and status != 'completed':
                    status = 'overdue'
                # Choose a manager from the same department
                manager = emp.employee_profile.manager
                task, created = Task.objects.get_or_create(
                    title=f"{title} ({emp.first_name})",
                    assigned_to=emp,
                    assigned_by=manager,
                    defaults={
                        'description': desc,
                        'priority': priority,
                        'due_date': due_date,
                        'status': status,
                    }
                )
                if created:
                    self.stdout.write(f'  Task created: "{title}" for {emp.username}')
                    Notification.objects.create(
                        recipient=emp,
                        message=f'New task assigned: {title}',
                        link=f'/task/{task.id}/'
                    )

        # ---------- Training Modules (same for all) ----------
        modules_data = [
            ('Django for Beginners', 'Learn the basics of Django: models, views, templates, and URL routing. Perfect for new developers.', 'https://docs.djangoproject.com/en/4.2/intro/'),
            ('Advanced Django ORM', 'Master complex queries, aggregations, and performance optimization techniques.', 'https://docs.djangoproject.com/en/4.2/topics/db/queries/'),
            ('Bootstrap 5 Crash Course', 'Build responsive, mobile-first sites quickly with the latest Bootstrap.', 'https://getbootstrap.com/docs/5.3/getting-started/introduction/'),
            ('Agile Project Management', 'Understand Scrum, Kanban, and how to run effective sprints.', 'https://www.atlassian.com/agile'),
            ('Effective Communication at Work', 'Improve your written and verbal communication skills for better collaboration.', 'https://www.coursera.org/learn/effective-business-communication'),
            ('Python Best Practices', 'Write clean, maintainable Python code following PEP 8 and common patterns.', 'https://realpython.com/tutorials/best-practices/'),
            ('Introduction to SQL', 'Learn to query databases, join tables, and optimize queries.', 'https://www.w3schools.com/sql/'),
            ('Time Management for Professionals', 'Techniques to prioritize tasks and boost productivity.', 'https://www.mindtools.com/pages/main/newMN_HTE.htm'),
        ]

        for title, desc, url in modules_data:
            module, created = TrainingModule.objects.get_or_create(
                title=title,
                defaults={
                    'description': desc,
                    'content_url': url,
                    'created_by': admin,
                }
            )
            if created:
                self.stdout.write(f'✓ Training module created: "{title}"')
                # Assign to random employees (2–5)
                assign_count = random.randint(2, min(5, len(all_employees)))
                assigned = random.sample(all_employees, assign_count)
                module.assigned_to.set(assigned)
                for emp in assigned:
                    Notification.objects.create(
                        recipient=emp,
                        message=f'New training module available: {title}',
                        link='/training/'
                    )

        # ---------- Mark some training as completed ----------
        for emp in all_employees:
            assigned_modules = list(emp.training_modules.all())
            if assigned_modules:
                for module in random.sample(assigned_modules, k=min(2, len(assigned_modules))):
                    progress, created = TrainingProgress.objects.get_or_create(
                        user=emp,
                        module=module,
                        defaults={'completed': True, 'completed_at': timezone.now() - timedelta(days=random.randint(1, 10))}
                    )
                    if created:
                        self.stdout.write(f'  {emp.username} completed "{module.title}"')
                        Notification.objects.create(
                            recipient=emp.employee_profile.manager,
                            message=f'{emp.get_full_name()} completed training: {module.title}',
                            link='/training/'
                        )

        self.stdout.write(self.style.SUCCESS('\n✅ Demo data seeding complete!'))
        self.stdout.write('\n🔑 Login credentials:')
        self.stdout.write('   Admin:    admin / Admin@123')
        self.stdout.write('   Managers: alice, bob, carol, david, eve (password: Manager@123)')
        self.stdout.write('   Employees: frank, grace, henry (Engineering); ivy, jack (Marketing); karen, leo (Sales); mia, noah (HR); olivia, paul (Operations) – password: Employee@123')