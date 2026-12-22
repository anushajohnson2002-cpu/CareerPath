import unittest
from pathlib import Path
import sys

from flask import render_template, session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app


class GrainientAssetTests(unittest.TestCase):
    def test_grainient_assets_exist_with_expected_defaults(self):
        css_path = ROOT / 'static' / 'css' / 'grainient.css'
        js_path = ROOT / 'static' / 'js' / 'grainient-bg.js'
        self.assertTrue(css_path.exists())
        self.assertTrue(js_path.exists())

        css = css_path.read_text(encoding='utf-8')
        self.assertIn('.grainient-container', css)
        self.assertIn('.grainient-canvas', css)
        self.assertIn('.cp-grainient-bg', css)
        self.assertIn('body.cp-grainient-active .cp-card', css)
        self.assertIn('body.cp-grainient-active .cp-page-banner', css)
        self.assertIn('body.cp-grainient-active .cp-career-hub-card', css)

        js = js_path.read_text(encoding='utf-8')
        self.assertRegex(js, r"const DEFAULT_COLORS = \[(?:'#[0-9a-fA-F]{6,8}'(?:,\s*)?){5}\];")
        for expected in (
            'DEFAULT_COLORS.slice()',
            'angle: 55',
            'flow: 0',
            'silk: 0.35',
            'grainAmount: 0.08',
            'grainAnimated: false',
            'interactive: false',
            'clickSwirl: false',
            'intro: false',
        ):
            self.assertIn(expected, js)


class GrainientTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.app.config['TESTING'] = True

    def test_grainient_absent_when_logged_out(self):
        with cp_app.app.test_request_context('/careers'):
            html = render_template('base.html')
        self.assertNotIn('cpGrainientBg', html)
        self.assertNotIn('grainient.css', html)
        self.assertNotIn('grainient-bg.js', html)

    def test_grainient_present_for_logged_in_student_pages(self):
        with cp_app.app.test_request_context('/student'):
            session['uid'] = 101
            session['role'] = 'student'
            session['name'] = 'Alex'
            html = render_template('base.html')
        self.assertIn('cp-grainient-active', html)
        self.assertIn('id="cpGrainientBg"', html)
        self.assertIn('static/css/grainient.css', html)
        self.assertIn('static/js/grainient-bg.js', html)

    def test_grainient_present_for_logged_in_admin_pages(self):
        with cp_app.app.test_request_context('/admin'):
            session['uid'] = 1
            session['role'] = 'admin'
            session['name'] = 'Admin'
            html = render_template('base.html')
        self.assertIn('cp-grainient-active', html)
        self.assertIn('id="cpGrainientBg"', html)
        self.assertIn('static/css/grainient.css', html)
        self.assertIn('static/js/grainient-bg.js', html)

    def test_grainient_excluded_on_landing_and_auth_even_if_session_exists(self):
        for path in ('/', '/student-login', '/admin-login', '/register'):
            with cp_app.app.test_request_context(path):
                session['uid'] = 101
                session['role'] = 'student'
                html = render_template('base.html')
            self.assertNotIn('cpGrainientBg', html, msg=f'Unexpected Grainient on {path}')
            self.assertNotIn('grainient-bg.js', html, msg=f'Unexpected Grainient script on {path}')
