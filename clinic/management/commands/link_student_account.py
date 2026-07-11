from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from clinic.models import Student, UserProfile


class Command(BaseCommand):
    help = 'Create and link a student record for an existing student account.'

    def add_arguments(self, parser):
        parser.add_argument('email')
        parser.add_argument('--name', required=True)
        parser.add_argument('--student-id', required=True)
        parser.add_argument('--grade', required=True)
        parser.add_argument('--dob', required=False, help='Date of birth in YYYY-MM-DD format. Defaults to 2010-01-01.')
        parser.add_argument('--gender', default='')
        parser.add_argument('--contact', default='')
        parser.add_argument('--address', default='')

    def handle(self, *args, **options):
        email = options['email'].lower()
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as exc:
            raise CommandError(f'No user found with email {email}.') from exc

        profile, _ = UserProfile.objects.get_or_create(user=user, defaults={'role': UserProfile.Role.STUDENT})
        if profile.student:
            self.stdout.write(self.style.WARNING(f'{email} is already linked to {profile.student.full_name}.'))
            return

        student_id = options['student_id']
        if Student.objects.filter(student_id_number=student_id).exists():
            raise CommandError(f'Student ID {student_id} already exists.')

        dob = options['dob'] or '2010-01-01'
        student = Student.objects.create(
            full_name=options['name'],
            date_of_birth=dob,
            gender=options['gender'],
            grade_class=options['grade'],
            student_id_number=student_id,
            contact_number=options['contact'],
            home_address=options['address'],
        )
        profile.role = UserProfile.Role.STUDENT
        profile.student = student
        profile.save()
        self.stdout.write(self.style.SUCCESS(f'Linked {email} to student record {student.student_id_number} at {timezone.localtime()}.'))
