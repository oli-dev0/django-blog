"""Django cases loaded only inside the disposable copied host."""
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.blog.checks import check_blog_import_storage, check_blog_internal_links
from apps.blog.internal_links import get_internal_link_destinations, resolve_internal_link
from apps.blog.models import (AuthorProfile, BlogCategory, BlogPost, BlogPostPublication,
                              BlogRichTextBlock, BlogSite, BlogImage)
from apps.blog.storage import PrivateBlogImportStorage
from apps.core.sites import get_site_definition

HOST = {'HTTP_HOST': '127.0.0.1:8000'}


def seed():
    user = get_user_model().objects.create_superuser('editor', password='temporary-test-password')
    author = AuthorProfile.objects.create(user=user, public_author_name='Example Author', slug='example-author')
    site = BlogSite.objects.create(slug='example')
    category = BlogCategory.objects.create(name='Development', slug='development')
    category.websites.add(site)
    post = BlogPost.objects.create(title='Example article', slug='example-article', summary='A useful introduction.',
                                  category=category, author=author, canonical_site_slug='example')
    BlogPostPublication.objects.create(post=post, site_slug='example')
    BlogRichTextBlock.objects.create(parent=post, region='main', ordering=1,
        body='<p>A useful article. <a data-blog-internal-key="blog-home">Blog home</a></p>')
    return user, post


class HostIntegrationTests(TestCase):
    def setUp(self):
        self.user, self.post = seed()

    def test_admin_preview_and_import_permissions(self):
        preview = reverse('admin:blogpost_preview', args=[self.post.pk]) + '?site=example'
        for path in (preview, reverse('admin:blogpost_import')):
            self.assertEqual(self.client.get(path, **HOST).status_code, 302)
        self.client.force_login(self.user)
        for path in (preview, reverse('admin:blogpost_import'), '/admin/',
                     '/admin/blog/blogpost/', f'/admin/blog/blogpost/{self.post.pk}/change/',
                     '/admin/blog/blogpost/add/'):
            response = self.client.get(path, **HOST)
            self.assertEqual(response.status_code, 200, path)
        response = self.client.get(preview, **HOST)
        self.assertIn('noindex', response.headers['X-Robots-Tag'])
        staff = get_user_model().objects.create_user('unprivileged', is_staff=True)
        self.client.force_login(staff)
        for path in (preview, reverse('admin:blogpost_import')):
            self.assertEqual(self.client.get(path, **HOST).status_code, 403)

    def test_admin_quick_start_creates_article(self):
        self.client.force_login(self.user)
        response = self.client.post('/admin/blog/blogpost/add/', {
            'title': 'First publication', 'site_slug': 'example', 'type': 'article',
            'author': self.post.author_id, 'category': self.post.category_id,
        }, **HOST)
        self.assertEqual(response.status_code, 302)
        created = BlogPost.objects.get(title='First publication')
        self.assertEqual(created.status, 'draft')
        self.assertEqual(created.canonical_site_slug, 'example')
        self.assertEqual(created.publications.get().site_slug, 'example')

    def test_example_json_imports_as_private_draft(self):
        from apps.blog.import_services import (validate_and_stage_blog_import,
            create_blog_post_from_import, ReviewedImportReferences, BlogImportPermissionError)
        from apps.blog.models import BlogTag
        payload = json.loads((settings.BASE_DIR / 'example-blog-article.json').read_text())
        tags = []
        for item in payload['article']['tags']:
            tag = BlogTag.objects.create(**item)
            tag.websites.add(BlogSite.objects.get(slug='example'))
            tags.append(tag)
        uploads = []
        for name in ('hero.jpg', 'before.jpg', 'after.jpg'):
            output = BytesIO()
            Image.new('RGB', (32, 24), 'navy').save(output, format='JPEG')
            uploads.append(SimpleUploadedFile(name, output.getvalue(), content_type='image/jpeg'))
        def source():
            return SimpleUploadedFile('article.json', json.dumps(payload).encode(), content_type='application/json')
        unauthorized = get_user_model().objects.create_user('unauthorized')
        with self.assertRaises(BlogImportPermissionError):
            validate_and_stage_blog_import(source(), uploads, unauthorized)
        session = validate_and_stage_blog_import(source(), uploads, self.user)
        references = ReviewedImportReferences(author=self.post.author, category=self.post.category,
            tags=tuple(tags), publication_sites=('example',), canonical_site='example')
        with self.captureOnCommitCallbacks(execute=True):
            imported = create_blog_post_from_import(session, references, self.user)
        self.assertEqual(imported.status, 'draft')
        self.assertEqual(imported.featured_image.processing_status, 'ready')
        self.assertEqual(self.client.get(f'/blog/{imported.slug}/', **HOST).status_code, 404)

    def test_reader_routes_metadata_and_draft_privacy(self):
        detail = '/blog/example-article/'
        self.assertEqual(self.client.get(detail, **HOST).status_code, 404)
        for path in ('/blog/', '/blog/rss/', '/sitemap.xml'):
            self.assertNotContains(self.client.get(path, **HOST), 'example-article')
        self.post.status = BlogPost.Status.PUBLISHED
        self.post.published_at = timezone.now()
        self.post.save()
        for path in ('/blog/', detail, '/blog/rss/', '/sitemap.xml',
                     '/blog/category/development/', '/blog/author/example-author/'):
            self.assertEqual(self.client.get(path, **HOST).status_code, 200, path)
        response = self.client.get(detail, **HOST)
        self.assertContains(response, 'http://127.0.0.1:8000/blog/example-article/')
        self.assertContains(response, 'href="/blog/"')
        schemas = re.findall(r'<script type="application/ld\+json">(.*?)</script>', response.content.decode(), re.S)
        self.assertEqual({json.loads(value)['@type'] for value in schemas}, {'BlogPosting', 'BreadcrumbList'})
        filtered = self.client.get('/blog/?q=absent', **HOST)
        self.assertNotContains(filtered, 'Example article')
        self.assertIn('noindex', filtered.headers['X-Robots-Tag'])
        for number in range(13):
            post = BlogPost.objects.create(title=f'Article {number}', slug=f'article-{number}',
                category=self.post.category, canonical_site_slug='example',
                status='published', published_at=timezone.now())
            BlogPostPublication.objects.create(post=post, site_slug='example')
        self.assertEqual(self.client.get('/blog/?page=2', **HOST).status_code, 200)
        self.assertEqual(self.client.get('/blog/', HTTP_HOST='unknown.example').status_code, 400)

    def test_template_and_default_registry_compatibility(self):
        from apps.blog.views import get_blog_template
        site = get_site_definition('example')
        self.assertEqual(get_blog_template(site, 'list'), 'blog/list.html')
        self.assertEqual(get_blog_template(replace(site, template_namespace='custom'), 'detail'), 'custom/blog/detail.html')
        self.assertEqual(resolve_internal_link('blog-home', ['example']), '/blog/')
        with override_settings():
            del settings.BLOG_INTERNAL_LINK_DESTINATIONS
            self.assertEqual(get_internal_link_destinations()[0].key, 'personal-home')
            with patch('apps.blog.internal_links.reverse', return_value='/legacy/') as mocked:
                self.assertEqual(resolve_internal_link('personal-home', ['personal_site']), '/legacy/')
                mocked.assert_called_once_with('personal_site:home')

    def test_invalid_link_configuration(self):
        valid = settings.BLOG_INTERNAL_LINK_DESTINATIONS[0]
        for entries in (None, [{}], [valid, valid], [{**valid, 'route_name': 'https://example.org'}],
                        [{**valid, 'allowed_site_slugs': ['unknown']}], [{**valid, 'route_name': 'missing'}]):
            with self.subTest(entries=entries), override_settings(BLOG_INTERNAL_LINK_DESTINATIONS=entries):
                self.assertEqual(check_blog_internal_links(None)[0].id, 'blog.E005')

    def test_real_image_helpers(self):
        from apps.blog.image_services import process_image, validate_image_bytes
        output = BytesIO()
        Image.new('RGB', (1000, 500), 'navy').save(output, format='PNG')
        upload = SimpleUploadedFile('hero.png', output.getvalue(), content_type='image/png')
        validate_image_bytes(upload)
        with self.assertRaises(ValidationError):
            validate_image_bytes(SimpleUploadedFile('invalid.png', b'not an image'))
        image = BlogImage.objects.create(original=upload, alt_text='A blue image')
        process_image(image)
        image.refresh_from_db()
        self.assertEqual(image.processing_status, 'ready')
        with Image.open(image.rendition_480.path) as rendition:
            self.assertEqual(rendition.size, (480, 240))


class HostSetupTests(TestCase):
    def test_taxonomy_form_creates_configured_website(self):
        from apps.blog.forms import BlogCategoryAdminForm
        self.assertFalse(BlogSite.objects.exists())
        BlogCategoryAdminForm()
        site = BlogSite.objects.get(slug='example')
        form = BlogCategoryAdminForm(data={'name': 'General', 'available_websites': [site.pk]})
        self.assertTrue(form.is_valid(), form.errors)
        category = form.save()
        self.assertEqual(category.slug, 'general')
        self.assertEqual(category.websites.get(), site)


class StorageBoundaryTests(TestCase):
    def test_boundaries_and_runtime_refusal(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            media = root / 'media'
            media.mkdir()
            alias = root / 'alias'
            alias.symlink_to(media, target_is_directory=True)
            storage = PrivateBlogImportStorage()
            for imports in (media, media / 'private', root, alias, alias / 'private'):
                with self.subTest(imports=imports), override_settings(MEDIA_ROOT=media, BLOG_IMPORT_ROOT=imports):
                    self.assertEqual(check_blog_import_storage(None)[0].id, 'blog.E004')
                    with self.assertRaises(ImproperlyConfigured):
                        storage.save('secret.txt', ContentFile(b'secret'))
            with override_settings(MEDIA_ROOT=media, BLOG_IMPORT_ROOT=root / 'private'):
                self.assertEqual(check_blog_import_storage(None), [])
                name = storage.save('secret.txt', ContentFile(b'secret'))
                with self.assertRaises(ValueError):
                    storage.url(name)

    @override_settings(DEBUG=True)
    def test_private_file_is_not_public_media(self):
        from types import ModuleType
        from django.conf.urls.static import static
        from django.core.files.storage import default_storage
        storage = PrivateBlogImportStorage()
        name = storage.save('known-secret.txt', ContentFile(b'private staging marker'))
        public = default_storage.save('public-proof.txt', ContentFile(b'public marker'))
        # Build the actual development media route while DEBUG is enabled;
        # Django's test runner normally loads the root URLconf with DEBUG=False.
        urls = ModuleType('test_media_urls')
        urls.urlpatterns = static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
        try:
            with override_settings(ROOT_URLCONF=urls):
                response = self.client.get('/media/' + public, **HOST)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b''.join(response.streaming_content), b'public marker')
                self.assertEqual(self.client.get('/media/' + name, **HOST).status_code, 404)
                response = self.client.get('/media/../private_blog_imports/' + name, **HOST)
                self.assertIn(response.status_code, (400, 404))
        finally:
            storage.delete(name)
            default_storage.delete(public)
