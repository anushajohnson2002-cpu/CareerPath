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
            self.assertIn('pill-nav', html)
            self.assertIn('pill-nav__bar', html)
            self.assertIn('cp-pill-submenu', html)
            self.assertNotIn('flowing-menu', html)

    def test_pill_navbar_css_loaded_without_flowing_menu(self):
        pill_css = (ROOT / 'static' / 'css' / 'pill-nav.css').read_text(encoding='utf-8')
        self.assertIn('.pill-nav__fill', pill_css)
        self.assertIn('.pill-nav__dot', pill_css)
        self.assertIn('.cp-pill-submenu', pill_css)
        self.assertFalse((ROOT / 'static' / 'css' / 'flowing-menu.css').exists())
        self.assertFalse((ROOT / 'static' / 'js' / 'flowing-menu.js').exists())
