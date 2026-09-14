"""Merge into the host root URLconf, e.g. config/urls.py."""
from xml.etree.ElementTree import Element, SubElement, tostring

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

from apps.blog.sitemaps import get_sitemap_entries
from apps.core.sites import require_site_for_host


def blog_sitemap(request):
    site = require_site_for_host(request.get_host())
    root = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for entry in get_sitemap_entries(request=request, site=site, languages=('en',)):
        item = SubElement(root, 'url')
        for key, value in entry.items():
            if value is not None:
                SubElement(item, key).text = str(value)
    return HttpResponse(tostring(root, encoding='utf-8', xml_declaration=True), content_type='application/xml')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('blog/', include('apps.blog.urls', namespace='blog')),
    path('sitemap.xml', blog_sitemap, name='sitemap'),
]
# Development only. Never expose BASE_DIR or BLOG_IMPORT_ROOT through a web server.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
