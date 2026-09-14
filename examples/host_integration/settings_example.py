"""Merge into an existing startproject settings.py (BASE_DIR remains the host's)."""
from urllib.parse import urlsplit

from django.conf import global_settings

# Keep the generated auth, admin, sessions, messages, contenttypes and staticfiles apps.
INSTALLED_APPS += [  # noqa: F821
    'content_editor',
    'django_prose_editor',
    'js_asset',
    'apps.blog.apps.BlogConfig',
]

# Set a real trusted origin before deployment. Never derive canonical URLs from requests.
BLOG_SITE_SLUG = 'example'
BLOG_SITE_NAME = 'Example'
BLOG_SITE_ORIGIN = 'http://127.0.0.1:8000'
ALLOWED_HOSTS = [urlsplit(BLOG_SITE_ORIGIN).hostname]
LANGUAGE_CODE = 'en'
LANGUAGES = [('en', 'English')]
USE_I18N = True
USE_TZ = True
# Insert after SessionMiddleware and before CommonMiddleware.
MIDDLEWARE.insert(  # noqa: F821
    MIDDLEWARE.index('django.middleware.common.CommonMiddleware'),  # noqa: F821
    'django.middleware.locale.LocaleMiddleware',
)
# Keep APP_DIRS=True and the generated request/auth/messages context processors.
TEMPLATES[0]['DIRS'] = [BASE_DIR / 'templates', *TEMPLATES[0]['DIRS']]  # noqa: F821
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # noqa: F821
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'  # noqa: F821
BLOG_IMPORT_ROOT = BASE_DIR / 'private_blog_imports'  # noqa: F821
# Preserve the host's default/staticfiles/custom aliases.
STORAGES = {
    **globals().get('STORAGES', global_settings.STORAGES),
    'blog_imports': {'BACKEND': 'apps.blog.storage.PrivateBlogImportStorage'},
}
BLOG_IMPORT_RETENTION_HOURS = 24
BLOG_IMPORT_CLEANUP_BATCH_SIZE = 100
BLOG_INTERNAL_LINK_DESTINATIONS = [
    {'key': 'blog-home', 'label': 'Blog home', 'route_name': 'blog:list',
     'allowed_site_slugs': [BLOG_SITE_SLUG]},
]
# Optional metadata and host stylesheet overrides, keyed by BLOG_SITE_SLUG.
BLOG_SITE_PUBLISHERS = {}
BLOG_SITE_SOCIAL_IMAGES = {}
BLOG_STYLESHEET_PATHS = {}
