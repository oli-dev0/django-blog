"""Run with python -m unittest tests.test_host_integration in the example venv."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


def assemble_host(destination):
    destination = Path(destination)
    subprocess.run([sys.executable, '-m', 'django', 'startproject', 'config', str(destination)], check=True)
    (destination / 'apps/core').mkdir(parents=True)
    for package in ('apps', 'apps/core'):
        (destination / package / '__init__.py').touch()
    shutil.copytree(ROOT / 'blog', destination / 'apps/blog', ignore=shutil.ignore_patterns('__pycache__'))
    examples = ROOT / 'examples/host_integration'
    for name in ('sites.py', 'image_processing.py'):
        shutil.copyfile(examples / name, destination / 'apps/core' / name)
    shutil.copyfile(examples / 'urls.py', destination / 'config/urls.py')
    # Verify merging the snippet preserves existing host storage aliases.
    namespace = {
        'BASE_DIR': destination, 'INSTALLED_APPS': [],
        'MIDDLEWARE': ['django.middleware.common.CommonMiddleware'],
        'TEMPLATES': [{'DIRS': []}],
        'STORAGES': {'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                     'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
                     'host_custom': {'BACKEND': 'django.core.files.storage.FileSystemStorage'}},
    }
    original_storages = namespace['STORAGES'].copy()
    exec(compile((examples / 'settings_example.py').read_text(), 'settings_example.py', 'exec'), namespace)
    assert all(namespace['STORAGES'][key] == value for key, value in original_storages.items())
    settings = destination / 'config/settings.py'
    with settings.open('a') as stream:
        stream.write('\n' + (examples / 'settings_example.py').read_text())
    shutil.copyfile(ROOT / 'tests/host_cases.py', destination / 'host_cases.py')
    shutil.copyfile(ROOT / 'docs/example-blog-article.json', destination / 'example-blog-article.json')
    # These existing modules have no site-registry or custom-shell requirements.
    for module in ('test_import_staging', 'test_import_media', 'test_images', 'test_embed_sharing', 'test_embed_sharing_javascript'):
        shutil.copyfile(ROOT / 'tests' / f'{module}.py', destination / f'{module}.py')
    (destination / 'config/legacy_test_settings.py').write_text(
        "from .settings import *\nBLOG_SITE_SLUG = 'product_site'\n"
        "BLOG_INTERNAL_LINK_DESTINATIONS = []\n")
    (destination / 'config/image_test_settings.py').write_text(
        "from .settings import *\nBLOG_SITE_SLUG = 'personal_site'\n"
        "BLOG_INTERNAL_LINK_DESTINATIONS = []\n")
    return destination


class CopiedHostTests(unittest.TestCase):
    def test_clean_project(self):
        with TemporaryDirectory(prefix='blog-host-') as directory:
            host = assemble_host(directory)
            env = {key: value for key, value in os.environ.items()
                   if key not in {'DJANGO_SETTINGS_MODULE', 'PYTHONPATH'}}
            commands = [
                ['check'], ['migrate', '--noinput'], ['collectstatic', '--noinput'],
                ['makemigrations', '--check', '--dry-run'],
                ['test', 'host_cases', 'test_import_staging', 'test_embed_sharing',
                 'test_embed_sharing_javascript', '--verbosity=1'],
                ['test', 'test_import_media', '--settings=config.legacy_test_settings', '--verbosity=1'],
                ['test', 'test_images', '--settings=config.image_test_settings', '--verbosity=1'],
            ]
            for arguments in commands:
                result = subprocess.run([sys.executable, 'manage.py', *arguments],
                                        cwd=host, env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                print(result.stdout, end='')
                print(result.stderr, end='')


if __name__ == '__main__':
    unittest.main()
