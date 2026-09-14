from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import FileSystemStorage, storages


def validate_import_storage_boundary():
    """Resolve both roots so symlink aliases cannot hide public/private overlap."""
    media = getattr(settings, 'MEDIA_ROOT', None)
    imports = getattr(settings, 'BLOG_IMPORT_ROOT', None)
    if not media or not imports:
        raise ImproperlyConfigured('MEDIA_ROOT and BLOG_IMPORT_ROOT must both be configured.')
    try:
        media, imports = Path(media).resolve(), Path(imports).resolve()
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        raise ImproperlyConfigured('Blog storage roots must be resolvable filesystem paths.') from error
    if media == imports or media in imports.parents or imports in media.parents:
        raise ImproperlyConfigured(
            'BLOG_IMPORT_ROOT and MEDIA_ROOT must be separate, non-nested directories.'
        )
    return imports


class PrivateBlogImportStorage(FileSystemStorage):
    """Filesystem storage for staged imports that deliberately has no URL."""

    @property
    def base_location(self):
        return str(validate_import_storage_boundary())

    @property
    def location(self):
        # Revalidate on every filesystem operation, including changed symlinks.
        return str(validate_import_storage_boundary())

    @property
    def base_url(self):
        return None

    def _clear_cached_properties(self, setting, **kwargs):
        super()._clear_cached_properties(setting, **kwargs)
        if setting == 'BLOG_IMPORT_ROOT':
            self.__dict__.pop('location', None)


def get_private_blog_import_storage():
    return storages['blog_imports']
