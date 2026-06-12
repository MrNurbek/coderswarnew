from pathlib import Path
from decouple import config
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = Path(config('FRONTEND_DIR', default=str(BASE_DIR.parent / 'frontend')))


def csv_config(name, default=''):
    return [item.strip() for item in config(name, default=default).split(',') if item.strip()]

SECRET_KEY = config('SECRET_KEY', default='dev-secret-key-change-in-production')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = csv_config('ALLOWED_HOSTS', default='localhost,127.0.0.1')
# Local dev: LAN IP (192.168.x.x, daphne, runserver) uchun barcha hostlarga ruxsat
if DEBUG:
    ALLOWED_HOSTS = ['*']
elif SECRET_KEY == 'dev-secret-key-change-in-production':
    raise ImproperlyConfigured('SECRET_KEY production uchun alohida, kuchli qiymat bo\'lishi kerak.')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_filters',
    'channels',
    # Local apps
    'apps.users',
    'apps.courses',
    'apps.gamification',
    'apps.social',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'
AUTH_USER_MODEL = 'users.User'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# ── DATABASE ─────────────────────────────────────────────────
_db_engine = config('DB_ENGINE', default='sqlite')
if _db_engine == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME', default='coderswar'),
            'USER': config('DB_USER', default='postgres'),
            'PASSWORD': config('DB_PASSWORD', default='postgres'),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# ── CACHE / REDIS ─────────────────────────────────────────────
USE_REDIS = config('USE_REDIS', default=False, cast=bool)
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')

if USE_REDIS:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
        }
    }
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {
                'hosts': [REDIS_URL],
            },
        },
    }
else:
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.dummy.DummyCache'}}
    CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}

# Celery Redis broker/result backend. In local DEBUG mode tasks may run eagerly;
# production Docker sets CELERY_TASK_ALWAYS_EAGER=False and starts worker/beat.
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=REDIS_URL)
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=REDIS_URL)
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Asia/Tashkent'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = config('CELERY_TASK_TIME_LIMIT', default=120, cast=int)
CELERY_TASK_SOFT_TIME_LIMIT = config('CELERY_TASK_SOFT_TIME_LIMIT', default=90, cast=int)
CELERY_WORKER_PREFETCH_MULTIPLIER = config('CELERY_WORKER_PREFETCH_MULTIPLIER', default=1, cast=int)
CELERY_TASK_ALWAYS_EAGER = config('CELERY_TASK_ALWAYS_EAGER', default=False, cast=bool)
CELERY_TASK_EAGER_PROPAGATES = config('CELERY_TASK_EAGER_PROPAGATES', default=DEBUG, cast=bool)

# ── AUTH ──────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── REST FRAMEWORK ────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=24),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    'ROTATE_REFRESH_TOKENS': True,
}

# ── CORS ──────────────────────────────────────────────────────
CORS_ALLOW_CREDENTIALS = True
if DEBUG:
    # Local dev: barcha originlarga ruxsat (LAN IP, Live Server, VS Code, ...)
    CORS_ALLOW_ALL_ORIGINS = True
else:
    # Production: faqat ro'yxatdagi domenlarga ruxsat
    CORS_ALLOWED_ORIGINS = csv_config(
        'CORS_ALLOWED_ORIGINS',
        default='https://coderswar.uz,https://www.coderswar.uz'
    )
    CSRF_TRUSTED_ORIGINS = csv_config(
        'CSRF_TRUSTED_ORIGINS',
        default='https://coderswar.uz,https://www.coderswar.uz'
    )

# ── EMAIL ─────────────────────────────────────────────────────
EMAIL_BACKEND = config(
    'EMAIL_BACKEND',
    default='django.core.mail.backends.smtp.EmailBackend'
)
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_FAIL_SILENTLY = config('EMAIL_FAIL_SILENTLY', default=DEBUG, cast=bool)


# ── DEFAULT FROM EMAIL ───────────────────────────────────────
DEFAULT_FROM_EMAIL = config('EMAIL_HOST_USER', default='noreply@coderswar.uz')

# ── EXTERNAL APIS ─────────────────────────────────────────────
JUDGE0_URL = config('JUDGE0_URL', default='http://localhost:2358')
JUDGE0_API_KEY = config('JUDGE0_API_KEY', default='')
JUDGE0_LANGUAGE_ID = config('JUDGE0_LANGUAGE_ID', default=51, cast=int)
JUDGE0_CPU_TIME_LIMIT = config('JUDGE0_CPU_TIME_LIMIT', default=2, cast=float)
JUDGE0_MEMORY_LIMIT = config('JUDGE0_MEMORY_LIMIT', default=262144, cast=int)
JUDGE0_REQUEST_TIMEOUT = config('JUDGE0_REQUEST_TIMEOUT', default=15, cast=int)
JUDGE0_POLL_INTERVAL = config('JUDGE0_POLL_INTERVAL', default=2, cast=float)
JUDGE0_POLL_ATTEMPTS = config('JUDGE0_POLL_ATTEMPTS', default=30, cast=int)
LOCAL_CODE_RUNNER = config('LOCAL_CODE_RUNNER', default=DEBUG, cast=bool)
if not DEBUG and LOCAL_CODE_RUNNER:
    raise ImproperlyConfigured('LOCAL_CODE_RUNNER productionda False bo\'lishi kerak. Untrusted kod faqat Judge0 orqali baholansin.')
OPENAI_API_KEY = config('OPENAI_API_KEY', default='')

# ── STATIC / MEDIA ────────────────────────────────────────────
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
# frontend/static/ -> /static/frontend/ (local dev + collectstatic uchun).
# Docker web container may start before frontend is synced on first deploy.
STATICFILES_DIRS = []
if (FRONTEND_DIR / 'static').exists():
    STATICFILES_DIRS.append(('frontend', FRONTEND_DIR / 'static'))
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

LANGUAGE_CODE = 'uz'
TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── PRODUCTION SECURITY ───────────────────────────────────
if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER   = True
    SESSION_COOKIE_SECURE        = True
    CSRF_COOKIE_SECURE           = True
    X_FRAME_OPTIONS              = 'DENY'
    # Nginx HTTPS'ni handle qiladi — Django redirect kerak emas
    SECURE_SSL_REDIRECT          = config('SECURE_SSL_REDIRECT', default=False, cast=bool)
    SECURE_PROXY_SSL_HEADER      = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS          = config('SECURE_HSTS_SECONDS', default=0, cast=int)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = config('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False, cast=bool)
    SECURE_HSTS_PRELOAD          = config('SECURE_HSTS_PRELOAD', default=False, cast=bool)

# ── LOGGING ───────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {'format': '[{levelname}] {asctime} {module}: {message}', 'style': '{'},
        'simple':  {'format': '[{levelname}] {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
    },
    'root': {'handlers': ['console'], 'level': 'INFO'},
    'loggers': {
        'django':          {'handlers': ['console'], 'level': 'WARNING', 'propagate': False},
        'apps':            {'handlers': ['console'], 'level': 'INFO',    'propagate': False},
    },
}
