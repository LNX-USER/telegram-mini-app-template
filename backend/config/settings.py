import hashlib
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

from .env import env, env_bool, env_int, env_list

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = env_bool("DJANGO_DEBUG")
SECRET_KEY = env("SECRET_KEY", "local-development-key-do-not-use-online" if DEBUG else "")
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
BOT_SECRET = env("BOT_SECRET")
APP_NAME = env("APP_NAME", "Mini App")

# The emulator signs users in without Telegram, so it exists only on a
# developer machine: debug is on and there is no real bot to protect.
EMULATOR = DEBUG and not TELEGRAM_BOT_TOKEN

if EMULATOR:
    TELEGRAM_BOT_TOKEN = "0:" + hashlib.sha256(SECRET_KEY.encode()).hexdigest()

if not DEBUG:
    missing = [
        name
        for name, value in {
            "SECRET_KEY": SECRET_KEY,
            "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
            "BOT_SECRET": BOT_SECRET,
        }.items()
        if not value
    ]
    if missing:
        raise ImproperlyConfigured(
            f"Set {', '.join(missing)} in .env, or DJANGO_DEBUG=true for local work."
        )

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")
if DEBUG and not EMULATOR:
    # Lets a local copy open inside real Telegram through a tunnel.
    ALLOWED_HOSTS.append(".trycloudflare.com")

INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "users",
    "ledger",
    "shop",
    "rewards",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if not DEBUG:
    # In development runserver gives out the static files itself.
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

if env("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB"),
            "USER": env("POSTGRES_USER", "postgres"),
            "PASSWORD": env("POSTGRES_PASSWORD"),
            "HOST": env("POSTGRES_HOST", "localhost"),
            "PORT": env("POSTGRES_PORT", "5432"),
            # Opening a connection for every request costs more than most of our queries.
            "CONN_MAX_AGE": 60,
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    # Separate files: the emulator has an administrator with a known password.
    SQLITE_NAME = "emulator.sqlite3" if EMULATOR else "db.sqlite3"
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": env("SQLITE_DB_PATH") or BASE_DIR / SQLITE_NAME,
            # Take the write lock at the start of a transaction, so two
            # requests cannot read the same balance and both spend it.
            "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
        }
    }

AUTH_USER_MODEL = "users.CustomUser"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in ("MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["users.authentication.InitDataAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Counted per user in each server process, so the real limit is a few times higher.
    "DEFAULT_THROTTLE_RATES": {"checkout": "20/min"},
    "EXCEPTION_HANDLER": "config.handlers.api_error",
}

SPECTACULAR_SETTINGS = {
    "TITLE": f"{APP_NAME} API",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Telegram does not renew init data while the app is open, so this is how long
# one visit can last.
TELEGRAM_AUTH_MAX_AGE_SECONDS = 86_400

# Coins for inviting a friend. 0 turns the bonus off.
REFERRAL_BONUS = env_int("REFERRAL_BONUS", 50)

# Physical goods can be paid in TON. An empty wallet turns this off.
TON_WALLET = env("TON_WALLET")
TON_NETWORK = env("TON_NETWORK", "mainnet")
if TON_NETWORK not in ("mainnet", "testnet"):
    raise ImproperlyConfigured("TON_NETWORK must be mainnet or testnet.")
TONCENTER_API_KEY = env("TONCENTER_API_KEY")

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
# HSTS and the redirect to https are the work of the proxy.
SILENCED_SYSTEM_CHECKS = ["security.W004", "security.W008"]

# For the admin: text written by users cannot run as a script there.
SECURE_CSP = {
    "default-src": [CSP.SELF],
    # Alpine.js inside the admin theme builds functions from attributes.
    "script-src": [CSP.SELF, CSP.UNSAFE_EVAL],
    "style-src": [CSP.SELF, CSP.UNSAFE_INLINE],
    "img-src": [CSP.SELF, "data:"],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.NONE],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}

TIME_ZONE = env("TIME_ZONE", "UTC")

UNFOLD = {
    "SITE_TITLE": f"{APP_NAME} admin",
    "SITE_HEADER": APP_NAME,
    "LOGIN": {"form": "users.forms.AdminLoginForm"},
    "COLORS": {
        "primary": {
            "50": "#eef3ff",
            "100": "#dde7ff",
            "200": "#bfd0ff",
            "300": "#94b0ff",
            "400": "#6288ff",
            "500": "#2b5bff",
            "600": "#2049e0",
            "700": "#1b3cb8",
            "800": "#1a3492",
            "900": "#1a2f74",
            "950": "#111d47",
        }
    },
}

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"

LOG_LEVEL = env("LOG_LEVEL", "INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"line": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "line", "level": LOG_LEVEL}
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    # httpx logs every address it calls, and the Bot API has the token in the address.
    "loggers": {"httpx": {"level": "WARNING"}},
}
