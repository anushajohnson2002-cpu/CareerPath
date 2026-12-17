import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app


class PillNavbarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_pill_navbar_renders_on_landing_and_inner_pages(self):
        for route in ('/', '/careers', '/student-login', '/register'):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertIn('cp-pill-shell', html)
            self.assertIn('cp-pill-dropdown', html)
            self.assertIn('cp-pill-stack-card', html)
            self.assertIn('cp-pill-thumb', html)
            self.assertNotIn('cp-pill-cta', html)

    def test_pill_navbar_css_defines_centered_frosted_pill_and_dark_ink(self):
        css = (ROOT / 'static' / 'css' / 'style.css').read_text(encoding='utf-8')
        self.assertIn('.cp-pill-shell', css)
        self.assertIn('.cp-pill-stack-card', css)
        self.assertIn('justify-content: center', css)
        self.assertIn('border-radius: 18px', css)
        self.assertIn('rgba(214, 217, 220, 0.62)', css)
        self.assertIn('backdrop-filter: blur(20px)', css)
        self.assertIn('#141517', css)
        landing_css = (ROOT / 'static' / 'css' / 'landing.css').read_text(encoding='utf-8')
        self.assertIn('position: fixed;', landing_css)
        self.assertIn('rgba(224, 227, 232, 0.56)', landing_css)
