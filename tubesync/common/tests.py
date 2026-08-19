import os.path
from django.conf import settings
from django.test import TestCase, Client
from .testutils import prevent_request_warnings
from .utils import (parse_database_connection_string, parse_key_value_string,
                    clean_filename)
from .errors import DatabaseConnectionError


class ErrorPageTestCase(TestCase):

    @prevent_request_warnings
    def test_error_403(self):
        c = Client()
        response = c.get('/error403')
        self.assertEqual(response.status_code, 403)

    @prevent_request_warnings
    def test_error_404(self):
        c = Client()
        response = c.get('/error404')
        self.assertEqual(response.status_code, 404)

    @prevent_request_warnings
    def test_error_500(self):
        c = Client()
        response = c.get('/error500')
        self.assertEqual(response.status_code, 500)


class HealthcheckTestCase(TestCase):

    def test_healthcheck(self):
        c = Client()
        response = c.get('/healthcheck')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), 'ok')


class CommonStaticTestCase(TestCase):

    def test_robots(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), settings.ROBOTS)

    def test_favicon(self):
        # /favicon.ico should be a redirect to the real icon somewhere in STATIC_FILES
        response = self.client.get('/favicon.ico')
        self.assertEqual(response.status_code, 302)
        # Given tests run with DEBUG=False calls to files in /static/ will fail, check
        # the file exists on disk in common/static/ manually
        root = settings.STATIC_ROOT
        root_parts = str(root).split(os.sep)
        url = response.url
        if url.startswith('/'):
            url = url[1:]
        url_parts = url.split(os.sep)
        if url_parts[0] == root_parts[-1]:
            del root_parts[-1]
            del url_parts[0]
        root_parts.append('common')
        root_parts.append('static')
        favicon_real_path = os.path.join(os.sep.join(root_parts),
                                         os.sep.join(url_parts))
        self.assertTrue(os.path.exists(favicon_real_path))


class UtilsTestCase(TestCase):

    def test_parse_database_connection_string(self):
        database_dict = parse_database_connection_string(
            'postgresql://tubesync:password@localhost:5432/tubesync')
        self.assertEqual(database_dict,
            {
                'DRIVER': 'postgresql',
                'ENGINE': 'django.db.backends.postgresql',
                'USER': 'tubesync',
                'PASSWORD': 'password',
                'HOST': 'localhost',
                'PORT': 5432,
                'NAME': 'tubesync',
                'CONN_HEALTH_CHECKS': True,
                'CONN_MAX_AGE': 0,
                'OPTIONS': dict(pool={
                    'max_size': 10,
                    'min_size': 3,
                    'num_workers': 2,
                    'timeout': 180,
                }),
            }
        )
        database_dict = parse_database_connection_string(
            'mysql://tubesync:password@localhost:3306/tubesync')
        self.assertEqual(database_dict,
            {
                'DRIVER': 'mysql',
                'ENGINE': 'django.db.backends.mysql',
                'USER': 'tubesync',
                'PASSWORD': 'password',
                'HOST': 'localhost',
                'PORT': 3306,
                'NAME': 'tubesync',
                'CONN_HEALTH_CHECKS': True,
                'CONN_MAX_AGE': 300,
                'OPTIONS': {'charset': 'utf8mb4'}
            }
        )
        # Invalid driver
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'test://tubesync:password@localhost:5432/tubesync')
        # No username
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://password@localhost:5432/tubesync')
        # No database name
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://tubesync:password@5432')
        # Invalid port
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://tubesync:password@localhost:test/tubesync')
        # Invalid port
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://tubesync:password@localhost:65537/tubesync')
        # Invalid username or password
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://tubesync:password:test@localhost:5432/tubesync')
        # Invalid database name
        with self.assertRaises(DatabaseConnectionError):
            parse_database_connection_string(
                'postgresql://tubesync:password@localhost:5432/tubesync/test')

    def test_parse_key_value_string(self):
        self.assertEqual(parse_key_value_string(''), {})
        self.assertEqual(
            parse_key_value_string('write_nfo=true'),
            {'write_nfo': 'true'})
        self.assertEqual(
            parse_key_value_string('write_nfo=true,days_to_keep=30'),
            {'write_nfo': 'true', 'days_to_keep': '30'})
        # surrounding whitespace is stripped from keys and values
        self.assertEqual(
            parse_key_value_string(' write_nfo = true , days_to_keep = 30 '),
            {'write_nfo': 'true', 'days_to_keep': '30'})
        # values may contain the pair separator
        self.assertEqual(
            parse_key_value_string('sub_langs=en,de,fr,write_nfo=true'),
            {'sub_langs': 'en,de,fr', 'write_nfo': 'true'})
        # repeated keys keep the last value
        self.assertEqual(
            parse_key_value_string('write_nfo=true,write_nfo=false'),
            {'write_nfo': 'false'})
        # values may contain the key=value separator
        self.assertEqual(
            parse_key_value_string('filter_text=^x=y$'),
            {'filter_text': '^x=y$'})
        # empty values are permitted
        self.assertEqual(
            parse_key_value_string('filter_text='),
            {'filter_text': ''})
        # tokens before the first key are skipped
        self.assertEqual(
            parse_key_value_string('orphan,write_nfo=true'),
            {'write_nfo': 'true'})
        # empty keys are skipped along with their continuation values
        self.assertEqual(
            parse_key_value_string('=value,orphan,write_nfo=true'),
            {'write_nfo': 'true'})
        # only a str is accepted
        with self.assertRaises(TypeError):
            parse_key_value_string(None)
        with self.assertRaises(TypeError):
            parse_key_value_string(dict())

    def test_clean_filename(self):
        self.assertEqual(clean_filename('a'), 'a')
        self.assertEqual(clean_filename('a\t'), 'a')
        self.assertEqual(clean_filename('a\n'), 'a')
        self.assertEqual(clean_filename('a a'), 'a a')
        self.assertEqual(clean_filename('a  a'), 'a  a')
        self.assertEqual(clean_filename('a\t\t\ta'), 'a   a')
        self.assertEqual(clean_filename('a\t\t\ta\t\t\t'), 'a   a')
