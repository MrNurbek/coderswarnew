from urllib.parse import urlparse

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


PLACEHOLDER_MARKERS = (
    'CHANGE_ME',
    'CHANGE_THIS',
    'your_',
    'sk-your',
    'YOUR_SERVER_IP',
)


class Command(BaseCommand):
    help = 'Validate production-critical environment settings before deploy.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--strict',
            action='store_true',
            help='Treat optional production warnings as errors.',
        )

    def handle(self, *args, **options):
        errors = []
        warnings = []

        self._require(not settings.DEBUG, 'DEBUG productionda False bo\'lishi kerak.', errors)
        self._require(
            settings.SECRET_KEY and settings.SECRET_KEY != 'dev-secret-key-change-in-production',
            'SECRET_KEY production uchun default qiymatda qolmasin.',
            errors,
        )
        self._require(not settings.LOCAL_CODE_RUNNER, 'LOCAL_CODE_RUNNER productionda False bo\'lishi kerak.', errors)
        self._require(getattr(settings, 'USE_REDIS', False), 'USE_REDIS productionda True bo\'lishi kerak.', errors)
        self._require(settings.CELERY_BROKER_URL, 'CELERY_BROKER_URL bo\'sh bo\'lmasin.', errors)
        self._require(not settings.CELERY_TASK_ALWAYS_EAGER, 'CELERY_TASK_ALWAYS_EAGER productionda False bo\'lishi kerak.', errors)

        db = settings.DATABASES.get('default', {})
        self._require(
            db.get('ENGINE') == 'django.db.backends.postgresql',
            'Production DB engine PostgreSQL bo\'lishi kerak.',
            errors,
        )
        for key in ('NAME', 'USER', 'PASSWORD', 'HOST', 'PORT'):
            self._require(db.get(key), f'DATABASES.default.{key} bo\'sh bo\'lmasin.', errors)

        self._require(settings.ALLOWED_HOSTS and settings.ALLOWED_HOSTS != ['*'], 'ALLOWED_HOSTS aniq domenlardan iborat bo\'lsin.', errors)
        self._require(getattr(settings, 'CORS_ALLOWED_ORIGINS', None), 'CORS_ALLOWED_ORIGINS productionda to\'ldirilsin.', errors)
        self._require(getattr(settings, 'CSRF_TRUSTED_ORIGINS', None), 'CSRF_TRUSTED_ORIGINS productionda to\'ldirilsin.', errors)

        judge0_url = getattr(settings, 'JUDGE0_URL', '')
        parsed_judge0 = urlparse(judge0_url)
        self._require(parsed_judge0.scheme in ('http', 'https') and parsed_judge0.netloc, 'JUDGE0_URL to\'g\'ri URL bo\'lishi kerak.', errors)
        if 'rapidapi.com' in judge0_url and not settings.JUDGE0_API_KEY:
            errors.append('RapidAPI Judge0 ishlatilsa JUDGE0_API_KEY majburiy.')

        for name, value in self._visible_settings(db).items():
            if isinstance(value, str) and any(marker.lower() in value.lower() for marker in PLACEHOLDER_MARKERS):
                errors.append(f'{name} placeholder qiymatda qolgan.')

        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            warnings.append('Email SMTP sozlamalari to\'liq emas; OTP/bildirishnoma email ishlamasligi mumkin.')
        if getattr(settings, 'SECURE_HSTS_SECONDS', 0) == 0:
            warnings.append('SECURE_HSTS_SECONDS=0. HTTPS to\'liq ishlashi tasdiqlangach HSTS yoqiladi.')

        if errors or (options['strict'] and warnings):
            for err in errors:
                self.stderr.write(self.style.ERROR(f'ERROR: {err}'))
            if options['strict']:
                for warn in warnings:
                    self.stderr.write(self.style.ERROR(f'ERROR: {warn}'))
            else:
                for warn in warnings:
                    self.stderr.write(self.style.WARNING(f'WARNING: {warn}'))
            raise CommandError('Production konfiguratsiyasi deployga tayyor emas.')

        for warn in warnings:
            self.stdout.write(self.style.WARNING(f'WARNING: {warn}'))
        self.stdout.write(self.style.SUCCESS('Production konfiguratsiyasi asosiy tekshiruvlardan o\'tdi.'))

    @staticmethod
    def _require(condition, message, errors):
        if not condition:
            errors.append(message)

    @staticmethod
    def _visible_settings(db):
        return {
            'SECRET_KEY': settings.SECRET_KEY,
            'DB_NAME': db.get('NAME', ''),
            'DB_USER': db.get('USER', ''),
            'DB_PASSWORD': db.get('PASSWORD', ''),
            'DB_HOST': db.get('HOST', ''),
            'JUDGE0_URL': getattr(settings, 'JUDGE0_URL', ''),
            'JUDGE0_API_KEY': getattr(settings, 'JUDGE0_API_KEY', ''),
            'EMAIL_HOST_USER': getattr(settings, 'EMAIL_HOST_USER', ''),
            'EMAIL_HOST_PASSWORD': getattr(settings, 'EMAIL_HOST_PASSWORD', ''),
        }
