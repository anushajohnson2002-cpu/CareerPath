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


class AuthAndCareersDarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_auth_pages_dark_theme_and_forms(self):
        for path in ('/student-login', '/admin-login', '/register'):
            html = self.client.get(path).get_data(as_text=True)
            self.assertNotIn('bg-light', html)
            self.assertNotIn('text-dark', html)
            self.assertNotIn('var(--cp-indigo)', html)
        reg_html = self.client.get('/register').get_data(as_text=True)
        self.assertIn('id="register-form"', reg_html)
        self.assertIn('id="reg-password"', reg_html)
        self.assertIn('id="reg-confirm-password"', reg_html)

    def test_careers_pages_dark_theme_and_filters(self):
        dir_html = self.client.get('/careers').get_data(as_text=True)
        self.assertNotIn('var(--cp-navy-deep)', dir_html)
        self.assertNotIn('bg-light', dir_html)
        self.assertIn('name="category"', dir_html)

        det_html = self.client.get('/careers/1').get_data(as_text=True)
        self.assertNotIn('var(--cp-indigo)', det_html)
        self.assertNotIn('bg-light', det_html)
        self.assertNotIn('text-dark', det_html)
