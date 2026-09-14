# Django Blog Showcase

This is a working example of a full-featured blog built with Django.

It goes beyond a basic title-and-body blog. Articles can use reusable content blocks, images, FAQs, related links, social embeds, search, filters, RSS feeds, and SEO metadata. There is also a structured import flow for preparing complete article drafts.

The project is shared as a showcase for anyone who wants to explore how these features can fit together in a real Django application.

The Blog package also includes an opt-in reference frontend. A host site can
set its Blog `template_namespace` to `blog` and expose the `blog` URL namespace
to use the app-owned list and detail shell, typography, theme control, and
static assets. Existing site-owned shells remain available for hosts that need
their own branding or layout.

## What you can explore

- A clear writing and publishing workflow in Django Admin
- Flexible article layouts made from reusable content blocks
- Search, categories, tags, authors, and article filters
- Image uploads, responsive image sizes, and comparison images
- FAQ sections and controlled links between articles and pages
- YouTube, X, and Reddit embeds with privacy and safety checks
- RSS feeds, sitemaps, sharing metadata, and other SEO basics
- JSON article imports with careful validation and cleanup
- Tests for the main publishing, security, and display behaviour

If you want the full technical detail, the [`docs/`](docs/) folder explains how each part works.

## A good place to start

You don't need to understand the whole project at once.

- Start with [`blog/models.py`](blog/models.py) to see how articles and content blocks are stored.
- Look at [`blog/admin.py`](blog/admin.py) for the writing and publishing experience.
- Browse [`blog/templates/blog/`](blog/templates/blog/) to see how articles are displayed.
- See [`blog/templates/blog/base.html`](blog/templates/blog/base.html) and
  [`blog/static/blog/css/shell.css`](blog/static/blog/css/shell.css) for the
  opt-in reference frontend.
- Read the [feature overview](docs/features.md) for a guided tour of the main parts.
- Check the [`tests/`](tests/) folder for practical examples of the expected behaviour.

## Using this code in another project

This repository contains the Blog part of a larger Django project. It isn't a complete website that you can run by itself.

Follow the [single-site quick start](examples/host_integration/README.md): copy
`blog/` to `apps/blog/`, copy the supplied site and image helpers to `apps/core/`,
install the example dependency list, and merge the settings and URL wiring. Then
run checks, migrations, static collection, and `createsuperuser`. The guide explains
the first author, website, category, and article setup, plus frontend customization.

The examples include every host helper consumed by Blog and work with ordinary
Django Admin. Private imports live outside public media. Multi-site adaptation
and Vanta styling are optional.

For the exact integration details, see:

- [Host integration examples](examples/host_integration/README.md)
- [Data model](docs/database.md)
- [Content blocks](docs/content-blocks.md)
- [Import workflow](docs/import.md)
- [Services and selectors](docs/services-selectors.md)
- [SEO and feeds](docs/SEO.md)
- [Test coverage](docs/tests-backend-web-api.md)

## A note about testing

The disposable harness assembles the actual app and integration examples into a
fresh Django project, without a private checkout or a persistent demo server:

```bash
python -m pip install -r examples/host_integration/requirements.txt
python -m unittest tests.test_host_integration
```

It checks setup, migrations, static collection, ordinary Admin, publication and
import privacy, image processing, reader routes, SEO, and storage boundaries.
Standalone frontend asset contracts can run without Django settings:

```bash
python -m unittest tests.test_reference_frontend_assets
```

Other extracted tests expect additional host routes, templates, site definitions,
and sometimes PostgreSQL. See [test coverage](docs/tests-backend-web-api.md) for
exact boundaries and browser verification results.

## Security and privacy

The Blog includes practical safety measures for rich text, uploads, imported files, internal links, publishing permissions, and third-party embeds. These are useful examples, but every project still needs its own secure Django settings, storage rules, trusted domains, dependency updates, and deployment checks.

No production data, private settings, credentials, or deployment configuration are included in this showcase.

## License

This project is available under the [MIT License](LICENSE).
