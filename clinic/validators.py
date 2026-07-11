import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class ComplexPasswordValidator:
    def validate(self, password, user=None):
        checks = [
            (len(password) >= 8, _('Password must be at least 8 characters long.')),
            (re.search(r'[A-Z]', password), _('Password must include at least one uppercase letter.')),
            (re.search(r'[a-z]', password), _('Password must include at least one lowercase letter.')),
            (re.search(r'\d', password), _('Password must include at least one number.')),
            (re.search(r'[^A-Za-z0-9]', password), _('Password must include at least one special character.')),
        ]
        errors = [message for passed, message in checks if not passed]
        if errors:
            raise ValidationError(errors)

    def get_help_text(self):
        return _('Your password must be at least 8 characters and include uppercase, lowercase, number, and special character.')
