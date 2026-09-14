"""Copy to apps/core/sites.py for one English Blog with a trusted origin."""
from dataclasses import dataclass
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import DisallowedHost, ImproperlyConfigured

# Compatibility constants for the optional historical internal-link defaults.
PERSONAL_SITE = 'personal_site'
SECONDARY_SITE = 'secondary_site'
PRODUCT_SITE = 'product_site'


@dataclass(frozen=True)
class SiteDefinition:
    slug: str
    name: str
    hosts: tuple[str, ...]
    template_namespace: str = 'blog'
    blog_url_namespace: str = 'blog'
    route_namespaces: tuple[str, ...] = ('blog',)


def get_site_origin(site_slug, *, scheme=None):
    if site_slug != settings.BLOG_SITE_SLUG:
        raise ImproperlyConfigured('Unknown Blog site slug.')
    origin = settings.BLOG_SITE_ORIGIN.rstrip('/')
    parts = urlsplit(origin)
    if (parts.scheme not in {'http', 'https'} or not parts.hostname
            or parts.username or parts.password or parts.path or parts.query or parts.fragment):
        raise ImproperlyConfigured('BLOG_SITE_ORIGIN must be an HTTP(S) origin without a path.')
    if scheme is not None and scheme not in {'http', 'https'}:
        raise ImproperlyConfigured('Invalid Blog URL scheme.')
    return f'{scheme or parts.scheme}://{parts.netloc}'


def get_blog_site_definitions():
    origin = get_site_origin(settings.BLOG_SITE_SLUG)
    return {settings.BLOG_SITE_SLUG: SiteDefinition(
        slug=settings.BLOG_SITE_SLUG, name=settings.BLOG_SITE_NAME,
        hosts=(urlsplit(origin).netloc.lower(),),
    )}


def get_site_definition(site_slug):
    return get_blog_site_definitions().get(site_slug)


def get_blog_site_slug_choices():
    return [(site.slug, site.name) for site in get_blog_site_definitions().values()]


def require_site_for_host(host):
    for site in get_blog_site_definitions().values():
        if host.lower() in site.hosts:
            return site
    raise DisallowedHost('This host is not configured for the Blog.')


def get_site_template_name(site, template_name):
    if site.template_namespace == 'blog':
        return template_name
    return f'{site.template_namespace}/{template_name}'


def build_site_absolute_url(site_slug, path, *, scheme=None):
    if not path.startswith('/') or path.startswith('//'):
        raise ValueError('Expected an absolute local path.')
    return get_site_origin(site_slug, scheme=scheme) + path
