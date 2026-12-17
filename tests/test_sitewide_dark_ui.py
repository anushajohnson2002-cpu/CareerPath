import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app


class SharedDarkShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_base_shell_uses_dark_theme_and_design_tokens(self):
        for route in ('/careers', '/student-login', '/register'):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertIn('data-bs-theme="dark"', html)
            self.assertIn('DM+Serif+Display', html)
            self.assertIn('Roboto+Mono', html)

        css = (ROOT / 'static' / 'css' / 'style.css').read_text(encoding='utf-8')
        self.assertIn('#0f1011', css)
        self.assertIn('#2e2e2e', css)
        self.assertIn('#00b3dd', css)
        self.assertNotIn('#f8fafc', css)
