# Integrate into an existing Django project

This is an extracted app, not a runnable demo or installable Django package.
The examples supply the missing host connections for one English website using
the included frontend and ordinary Django Admin. Vanta is optional.

## Basic setup

Use a Django project with the normal `startproject` settings and a Python version
supported by your chosen Django release (the harness was tested on Python 3.13
and Django 6.1.1). Run commands below from that project's directory, alongside
`manage.py`. Replace `/path/to/django-blog` with this checkout's location.

1. Install the tested integration dependencies into your virtual environment:

   ```bash
   python -m pip install -r /path/to/django-blog/examples/host_integration/requirements.txt
   ```

   These include Content Editor, Prose Editor, JS Asset, NH3, Pillow, Pygments,
   and JSON Schema. Bleach and Vanta are not required. The ranges describe the
   supported integration target, not a test matrix of every version combination.

2. Copy `blog/` to `apps/blog/`. Create `apps/__init__.py` and
   `apps/core/__init__.py` if they do not exist. Copy
   [`sites.py`](sites.py) to `apps/core/sites.py` and
   [`image_processing.py`](image_processing.py) to `apps/core/image_processing.py`.
   If your host already has these modules, merge the helpers instead of replacing
   them. Keep the `apps.blog` layout and all existing migrations intact.

3. Merge [`settings_example.py`](settings_example.py) into your settings after
   the generated settings. It adds the app/editor static assets, English locale
   handling, template directory, public media, and private import storage.
   Keep the generated Admin/auth/session/message middleware and context processors.
   Insert LocaleMiddleware only once, after SessionMiddleware and before
   CommonMiddleware. Preserve any existing template directories and storage aliases.
   Public media must support local filesystem paths for image processing.

4. Merge [`urls.py`](urls.py) into your root URLconf, such as `config/urls.py`.
   It exposes `/admin/`, `/blog/`, `/blog/rss/`, and `/sitemap.xml`. If you already
   have a sitemap, merge `get_sitemap_entries()` into it rather than adding a
   competing endpoint. These routes have no language prefix; LocaleMiddleware
   sets English on each request, including requests with another browser language.

5. Prepare the database and assets, then create an administrator:

   ```bash
   python manage.py check
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   python manage.py runserver 127.0.0.1:8000
   ```

   Open `http://127.0.0.1:8000/blog/` and `/admin/`. The list starts empty.
   `Ctrl+C` stops the local server. Deployment remains the host project's concern;
   use its normal secure settings, database, static-file serving, and permissions.

## First publication

In Admin, create an **Author** linked to a user, with a public name and slug
(`example-author` for the JSON example). The website is configured by
`BLOG_SITE_SLUG` and `BLOG_SITE_NAME`; there is no separate Website Admin screen.
Opening a category or tag form creates its configured website record automatically.
Create a **Category**, give it a name, and select **Example** under **Available on
websites**. The slug is generated from its name. Tags are optional; assign each
used tag to the same website as well.

Choose **New article** and enter its title, site, type, author, and category.
The quick-start form creates a draft with a generated slug and initial publication
and canonical website. In the resulting editor, add a summary and meaningful
content, such as a rich-text block, then save. Use **Preview** to inspect
the draft, then **Mark ready** and **Publish now**. The publishing screen checks
required metadata, content, taxonomy availability, and image readiness. A
superuser can perform these actions; ordinary staff need the corresponding Blog
view/add/change and publish permissions. Draft detail URLs stay private.

Images are optional for a first article. When adding one, upload JPEG, PNG, or
WebP, supply alternative text unless decorative, and wait for ready renditions.
The supplied four image helpers validate, normalize orientation, resize, and
encode images without relying on another project.

For JSON import, the [v2 example](../../docs/example-blog-article.json) uses
`example`, `example-author`, and the `blog-home` internal destination. Create the
author first. Select `hero.jpg`, `before.jpg`, and `after.jpg` together with the
JSON (the JSON's `images/` paths match these uploaded basenames). Supply your own
images matching the descriptions or adapt both files and descriptions. On the
review screen, confirm creation of missing Development/Django/Publishing taxonomy
and its website assignments. Related articles are deliberately empty; add only
slugs that already exist. Import creates a separate draft, never a publication.
See [the import guide](../../docs/import.md) for the full contract and cleanup.

## Private imports

`BLOG_IMPORT_ROOT = BASE_DIR / 'private_blog_imports'` is a sibling of public
`MEDIA_ROOT`, and uses the dedicated `blog_imports` alias. The settings example
merges that alias into the host's storage registry. Staged files have no storage
URL. Django check `blog.E004` and filesystem operations reject equal or nested
roots, including overlap through symlinks in either direction.

Only expose `MEDIA_ROOT` through a public media web-server mount. Never expose
`BASE_DIR`, the private directory, or an alias to that directory. The application
cannot inspect external proxy mounts or protect files published by another
service. Keep private directory permissions restricted to the application user.
The default private directory names are excluded from Git; ignore any custom
staging directory too. Schedule the documented expired-import cleanup in your host.

## Change the name, origin, or shell

Set `BLOG_SITE_NAME` to change the header and site metadata. Set
`BLOG_SITE_ORIGIN` to your trusted HTTP(S) origin, including a development port
when applicable. The adapter derives its allowed host from that origin and
rejects unknown hosts; canonical URLs never use an incoming Host header as their
origin. Keep `ALLOWED_HOSTS` aligned with your configured hosts.

The reference presentation uses `template_namespace='blog'` and the `blog` URL
namespace. Override `templates/blog/base.html` in your host to customize the shell;
keep the existing content/script blocks, theme control hooks, and Blog styles.
The `favicon` block defaults to an empty icon to avoid a missing-file request;
override it when you have a real favicon.
The existing layout, typography, colors, image viewer, filters, sharing, and read
mode work without modification. `BLOG_STYLESHEET_PATHS` selects the article
stylesheet for host-owned shells; the reference base itself loads `shell.css`
and `article.css`, so change that base when adding an override stylesheet.

Optional metadata uses site-slug keys and real host-owned static assets:

```python
BLOG_SITE_PUBLISHERS = {
    'example': {
        'type': 'Organization',
        'name': 'Your publication',
        'home_url_name': 'blog:list',
        'logo_path': 'branding/logo.png',
    },
}
BLOG_SITE_SOCIAL_IMAGES = {
    'example': ('branding/social.png', 'Your social image description'),
}
```

Leave these empty until those files exist. Collect static files after changes.

## Optional multi-site adaptation

Replace the single-site adapter with your host registry while preserving every
interface in [`site_contract.py`](site_contract.py). Map each trusted host to a
site, configure a trusted origin per site, and expose the required Blog URL
namespace. Site-owned templates use `<template_namespace>/blog/list.html` and
`detail.html`. Keep taxonomy and publication assignments consistent across sites.
This is an optional extension, not required setup for one website.

`BLOG_INTERNAL_LINK_DESTINATIONS` is a list of dictionaries with `key`, `label`,
`route_name`, and `allowed_site_slugs`. The example supplies only `blog-home` →
`blog:list`. Use named, argument-free routes, not arbitrary URLs; keys must be
unique and sites configured. A destination must permit every publication site
assigned to an article. Invalid custom configuration fails `blog.E005`. An empty
list disables destinations; leaving the setting unset retains the historical
personal/secondary/product defaults, whose named routes must exist in that host.

## Verification boundaries

See [test coverage](../../docs/tests-backend-web-api.md) for the disposable host
command, exact coverage, and older tests that still need a richer multi-site host.
The harness copies these actual snippets and app files into a temporary
`startproject` project, runs migrations and static collection, and removes it
when finished. It is test infrastructure, not a shipped demo server.
