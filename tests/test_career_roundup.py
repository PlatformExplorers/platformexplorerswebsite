import copy
import importlib.util
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('career_roundup', ROOT / 'tools/career_roundup.py')
career = importlib.util.module_from_spec(spec)
spec.loader.exec_module(career)
FOLDER = ROOT / 'blog/global-tech-job-opportunities-7-december-2026'


class RoundupTest(unittest.TestCase):
    def setUp(self):
        self.jobs, self.checked = career.load_opportunities(FOLDER / 'opportunities.yml', yaml.SafeLoader)
        metadata = (FOLDER / 'index.md').read_text(encoding='utf-8').split('---', 2)[1]
        self.post = yaml.safe_load(metadata)

    def test_all_remaining_roles_and_original_urls(self):
        self.assertEqual(len(self.jobs), 40)
        self.assertEqual({j['id'] for j in self.jobs}, set(range(1, 42)) - {30})
        self.assertNotIn('Manulife', {j['company'] for j in self.jobs})
        output = career.render(self.post, '<p>Introduction.</p>', self.jobs, self.checked)
        self.assertEqual(output.count('class="career-job"'), 40)
        for job in self.jobs:
            self.assertIn(career.esc(job['url']), output)
            self.assertIn(career.esc(job['title']), output)
            for value in job['details'].values():
                self.assertIn(career.esc(value), output)
        self.assertNotIn('unverified', output.lower())
        self.assertNotIn('JobPosting', output)

    def test_tracking_removed_functional_parameters_retained(self):
        url = career.clean_url('https://example.com/apply?job=123&utm_source=chatgpt.com&lang=en&fbclid=abc#apply')
        self.assertEqual(url, 'https://example.com/apply?job=123&lang=en#apply')
        with self.assertRaises(ValueError):
            career.clean_url('javascript:alert(1)')

    def test_edition_dates_are_not_application_window(self):
        output = career.render(self.post, '<p>Introduction.</p>', self.jobs, self.checked)
        self.assertIn('7–13 December 2026', output)
        self.assertIn('not a shared application window', output)
        self.assertIn('9 December 2026', output)
        self.post.update(editionStart='2026-12-28', editionEnd='2027-01-03')
        output = career.render(self.post, '<p>Introduction.</p>', self.jobs, self.checked)
        self.assertIn('28 December 2026 – 3 January 2027', output)
        self.post['editionEnd'] = '2026-12-01'
        with self.assertRaisesRegex(ValueError, 'before its start'):
            career.render(self.post, '<p>Introduction.</p>', self.jobs, self.checked)

    def test_toc_targets_and_promo_order(self):
        output = career.render(self.post, '<p>Introduction.</p>', self.jobs, self.checked)
        for anchor in re.findall(r'href="#([^"]+)"', output):
            self.assertIn('id="' + anchor + '"', output)
        self.assertLess(output.index('after-africa'), output.index('id="europe"'))
        self.assertLess(output.index('after-europe'), output.index('id="asia"'))
        self.assertLess(output.index('after-middle-east'), output.index('id="north-america"'))
        self.assertIn('https://discord.gg/9USF3U8Ch', output)
        self.assertIn('href="/newsletter.html"', output)

    def test_content_escaped_and_external_links_secure(self):
        jobs = copy.deepcopy(self.jobs)
        jobs[0]['title'] = '<script>alert(1)</script>'
        output = career.render(self.post, '<p>Introduction.</p>', jobs, self.checked)
        self.assertNotIn('<script>alert', output)
        class Check(HTMLParser):
            def handle_starttag(parser, tag, attrs):
                values = dict(attrs)
                if tag == 'a' and values.get('href', '').startswith('https:'):
                    self.assertEqual(values.get('target'), '_blank')
                    self.assertIn('noopener', values.get('rel', ''))
                    self.assertIn('noreferrer', values.get('rel', ''))
        Check().feed(output)


if __name__ == '__main__':
    unittest.main()
