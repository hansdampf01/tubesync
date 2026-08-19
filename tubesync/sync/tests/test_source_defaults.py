import logging
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from sync.forms import get_source_defaults


class GetSourceDefaultsTestCase(TestCase):

    def setUp(self):
        # Disable general logging for test case
        logging.disable(logging.CRITICAL)

    def tearDown(self):
        logging.disable(logging.NOTSET)

    @override_settings(SOURCE_DEFAULTS='')
    def test_empty_setting(self):
        self.assertEqual(get_source_defaults(), {})

    @override_settings(SOURCE_DEFAULTS=(
        'write_nfo=true,embed_metadata=1,copy_thumbnails=yes,'
        'delete_old_media=false,days_to_keep=30,'
        'source_resolution=2160p,source_vcodec=VP9,source_acodec=OPUS,'
        'index_schedule=3600,fallback=c,sub_langs=en,de'
    ))
    def test_valid_values_are_cleaned(self):
        defaults = get_source_defaults()
        self.assertEqual(defaults, {
            'write_nfo': True,
            'embed_metadata': True,
            'copy_thumbnails': True,
            'delete_old_media': False,
            'days_to_keep': 30,
            'source_resolution': '2160p',
            'source_vcodec': 'VP9',
            'source_acodec': 'OPUS',
            'index_schedule': 3600,
            'fallback': 'c',
            'sub_langs': 'en,de',
        })

    @override_settings(SOURCE_DEFAULTS={'write_nfo': 'true'})
    def test_setting_may_be_a_dict(self):
        self.assertEqual(get_source_defaults(), {'write_nfo': True})

    @override_settings(SOURCE_DEFAULTS=(
        'sponsorblock_categories=sponsor,selfpromo,write_nfo=true'
    ))
    def test_multiple_choice_values(self):
        self.assertEqual(get_source_defaults(), {
            'sponsorblock_categories': ['sponsor', 'selfpromo'],
            'write_nfo': True,
        })

    @override_settings(SOURCE_DEFAULTS='no_such_field=1,write_nfo=true')
    def test_unknown_field_is_skipped(self):
        self.assertEqual(get_source_defaults(), {'write_nfo': True})

    @override_settings(SOURCE_DEFAULTS=(
        # fields which identify a source cannot have default values
        'name=somename,directory=somedir,key=somekey,'
        'source_type=c,write_nfo=true'
    ))
    def test_field_not_in_allow_list_is_skipped(self):
        self.assertEqual(get_source_defaults(), {'write_nfo': True})

    @override_settings(SOURCE_DEFAULTS='write_nfo=maybe,embed_metadata=true')
    def test_invalid_boolean_is_skipped(self):
        self.assertEqual(get_source_defaults(), {'embed_metadata': True})

    @override_settings(SOURCE_DEFAULTS='days_to_keep=soon,write_nfo=true')
    def test_invalid_integer_is_skipped(self):
        self.assertEqual(get_source_defaults(), {'write_nfo': True})

    @override_settings(SOURCE_DEFAULTS='source_vcodec=vp9,write_nfo=true')
    def test_invalid_choice_is_skipped(self):
        # choices are case-sensitive, 'vp9' is not a valid choice
        self.assertEqual(get_source_defaults(), {'write_nfo': True})

    @override_settings(SOURCE_DEFAULTS='index_schedule=999,write_nfo=true')
    def test_invalid_choice_number_is_skipped(self):
        self.assertEqual(get_source_defaults(), {'write_nfo': True})


class AddSourceViewDefaultsTestCase(TestCase):

    def setUp(self):
        # Disable general logging for test case
        logging.disable(logging.CRITICAL)

    def tearDown(self):
        logging.disable(logging.NOTSET)

    @override_settings(SOURCE_DEFAULTS=(
        'write_nfo=true,days_to_keep=30,source_resolution=2160p'
    ))
    def test_add_source_form_uses_defaults(self):
        c = Client()
        response = c.get(reverse('sync:add-source'))
        self.assertEqual(response.status_code, 200)
        initial = response.context['form'].initial
        self.assertEqual(initial.get('write_nfo'), True)
        self.assertEqual(initial.get('days_to_keep'), 30)
        self.assertEqual(initial.get('source_resolution'), '2160p')
        # fields without a configured default are not affected
        self.assertNotIn('write_json', initial)

    @override_settings(SOURCE_DEFAULTS='write_nfo=true')
    def test_add_source_query_string_still_prepopulates(self):
        c = Client()
        url = reverse('sync:add-source')
        response = c.get(f'{url}?name=testname&directory=testdir')
        self.assertEqual(response.status_code, 200)
        initial = response.context['form'].initial
        self.assertEqual(initial.get('write_nfo'), True)
        self.assertEqual(initial.get('name'), 'testname')
        self.assertEqual(initial.get('directory'), 'testdir')

    def test_add_source_without_defaults(self):
        c = Client()
        response = c.get(reverse('sync:add-source'))
        self.assertEqual(response.status_code, 200)
        initial = response.context['form'].initial
        self.assertNotIn('write_nfo', initial)
