import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

ON_VERCEL = os.getenv("VERCEL") == "1"
SECRET_KEY = os.getenv("SECRET_KEY", "")
if ON_VERCEL and not SECRET_KEY:
    raise RuntimeError("Set SECRET_KEY in the Vercel project environment.")
SECRET_KEY = SECRET_KEY or "dev-only-ojt-monitor-change-this-key-before-any-deployment"
DEBUG = not ON_VERCEL and os.getenv("DEBUG", "1") == "1"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
for hostname_var in (
    "RENDER_EXTERNAL_HOSTNAME",
    "VERCEL_URL",
    "VERCEL_PROJECT_PRODUCTION_URL",
    "VERCEL_BRANCH_URL",
):
    hostname = os.getenv(hostname_var, "").strip()
    if hostname:
        if hostname not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(hostname)
        origin = f"https://{hostname}"
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",
    "accounts",
    "organizations",
    "placements",
    "attendance",
    "accomplishments",
    "evaluations",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]

DATABASE_URL = (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip()
if ON_VERCEL and not DATABASE_URL.startswith(("postgresql://", "postgres://")):
    raise RuntimeError("Set DATABASE_URL (or POSTGRES_URL) to a persistent PostgreSQL connection on Vercel.")
DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").strip().lower()
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=0 if ON_VERCEL else 600,
            ssl_require=os.getenv("DB_SSL_REQUIRE", "1" if not DEBUG else "0") == "1",
        )
    }
elif DB_ENGINE in {"postgresql", "postgres"}:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB", "ojtmonitor"),
            "USER": os.getenv("POSTGRES_USER", "ojtmonitor"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", "ojtmonitor"),
            "HOST": os.getenv("POSTGRES_HOST", "localhost"),
            "PORT": os.getenv("POSTGRES_PORT", "5432"),
        }
    }
elif DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise RuntimeError("DB_ENGINE must be sqlite or postgresql, or set DATABASE_URL.")

AUTH_USER_MODEL = "accounts.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Manila"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if ON_VERCEL
            else "whitenoise.storage.CompressedStaticFilesStorage"
        ),
    },
}
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
blob_configured = bool(
    os.getenv("BLOB_READ_WRITE_TOKEN", "").strip()
    or os.getenv("BLOB_STORE_ID", "").strip()
)
media_bucket = os.getenv("OJT_MEDIA_BUCKET", "").strip()
if blob_configured:
    STORAGES["default"] = {
        "BACKEND": "config.storage.VercelBlobStorage",
        "OPTIONS": {
            "access": os.getenv("VERCEL_BLOB_ACCESS", "public").strip() or "public",
        },
    }
elif media_bucket:
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": media_bucket,
            "region_name": os.getenv("AWS_S3_REGION_NAME", "us-east-1"),
            "endpoint_url": os.getenv("AWS_S3_ENDPOINT_URL") or None,
            "default_acl": None,
            "querystring_auth": True,
            "file_overwrite": False,
        },
    }
elif ON_VERCEL:
    raise RuntimeError(
        "Configure Vercel Blob (BLOB_READ_WRITE_TOKEN / BLOB_STORE_ID) or OJT_MEDIA_BUCKET on Vercel."
    )

LOGIN_URL = "/dashboard/login/"
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/dashboard/login/"

CORS_ALLOW_ALL_ORIGINS = DEBUG or os.getenv("CORS_ALLOW_ALL_ORIGINS", "0") == "1"
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=8),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Internship and OJT Monitoring API",
    "DESCRIPTION": (
        "Authenticated APIs for internship profiles, placements, attendance, "
        "accomplishments, supervisor validation, evaluations, and reports. "
        "Location coordinates stored with attendance are supportive context only "
        "and are not treated as proof of presence."
    ),
    "VERSION": "1.0.0",
}

# Daily rendered hours cannot exceed this. A same-day time-out before time-in is rejected.
MAX_DAILY_HOURS = 12
MAX_UPLOAD_MB = 4 if ON_VERCEL else 5
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
ALLOWED_ATTACHMENT_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx"}
ANDROID_APK_DOWNLOAD_URL = os.getenv(
    "ANDROID_APK_DOWNLOAD_URL",
    "https://xksnvtmnvcfruxsz.public.blob.vercel-storage.com/releases/ojt-monitor.apk?download=1",
)
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://ojt-monitor-web.vercel.app/")
