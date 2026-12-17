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
