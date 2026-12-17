import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app


class BaseShellIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_base_template_exposes_landing_hooks(self):
        base_html = (ROOT / 'templates' / 'base.html').read_text(encoding='utf-8')
        self.assertIn('{% block body_class %}', base_html)
        self.assertIn('{% block fonts_extra %}', base_html)
        self.assertIn('{% block navbar %}', base_html)

    def test_non_landing_routes_keep_default_shell(self):
        for route in ('/careers', '/student-login', '/register'):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertNotIn('cp-landing', html)
            self.assertIn('class="navbar navbar-expand-lg cp-navbar"', html)


class LandingStylesheetTests(unittest.TestCase):
    def test_landing_css_tokens_contrast_and_anti_goals(self):
        css = (ROOT / 'static' / 'css' / 'landing.css').read_text(encoding='utf-8')
        for token in (
            '--color-obsidian: #0f1011',
            '--color-abyss: #090a0b',
            '--color-graphite: #2e2e2e',
            '--color-steel: #3f4041',
            '--color-silver: #cacaca',
            '--color-iris-gleam: #847dff',
            '--color-cyan-signal: #00b3dd',
            '--color-pale-iris: #d1c9ff',
            '--color-deep-iris: #4b49aa',
            '--color-orchid-bloom: #dd90d8',
            '--color-periwinkle: #90b8f0',
        ):
            self.assertIn(token, css)
        self.assertIn('backdrop-filter: blur(24px)', css)
        self.assertIn('body.cp-landing', css)
        # Ensure Cyan Signal is not used as a chromatic category tile fill
        self.assertNotIn('.cp-tile-cyan', css)
        # Ensure light chromatic tiles specify dark foreground ink
        self.assertIn('.cp-tile-pale-iris', css)
        self.assertIn('color: var(--color-void)', css)
        # Ensure flat elevation on cards
        self.assertIn('box-shadow: none', css)
