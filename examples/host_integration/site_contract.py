"""The complete single-site adapter is in sites.py; copy it to apps/core/sites.py.

For a multi-site host, preserve these interfaces:

build_site_absolute_url(site_slug, path, *, scheme=None) -> str
get_site_origin(site_slug, *, scheme=None) -> str
get_blog_site_definitions() -> mapping[str, SiteDefinition]
get_blog_site_slug_choices() -> iterable[tuple[str, str]]
get_site_definition(site_slug) -> SiteDefinition | None
get_site_template_name(site, template_name) -> str
require_site_for_host(host) -> SiteDefinition (reject unknown hosts)

SiteDefinition exposes slug, name, hosts, template_namespace,
blog_url_namespace and route_namespaces. The adapter's three legacy constants
remain available for backwards-compatible internal-link defaults.
"""
