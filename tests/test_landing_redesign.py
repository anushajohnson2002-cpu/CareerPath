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
            self.assertIn('cp-navbar', html)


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
        self.assertIn('body.cp-landing', css)
        # Ensure Cyan Signal is not used as a chromatic category tile fill
        self.assertNotIn('.cp-tile-cyan', css)
        # Ensure light chromatic tiles specify dark foreground ink
        self.assertIn('.cp-tile-pale-iris', css)
        self.assertIn('color: var(--color-void)', css)
        # Ensure flat elevation on cards
        self.assertIn('box-shadow: none', css)


class LandingTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_landing_renders_design_system_sections_and_assets(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('class="cp-landing"', html)
        self.assertIn('static/css/landing.css', html)
        self.assertIn('DM+Serif+Display', html)
        self.assertIn('Roboto+Mono', html)
        self.assertIn('cp-silver-card', html)
        self.assertIn('cp-showcase-frame', html)
        self.assertIn('cp-tile-iris', html)
        self.assertIn('CAREER PATHS', html)
        self.assertIn('Discover My Career', html)
        self.assertIn('Explore All Careers', html)
        self.assertIn('cp-keycaps-stage', html)
        self.assertIn('cp-keycap', html)
        self.assertIn('cp-silk-canvas', html)
        self.assertIn('silk-bg.js', html)

        silk_resp = self.client.get('/static/js/silk-bg.js')
        try:
            self.assertEqual(silk_resp.status_code, 200)
        finally:
            silk_resp.close()

        css_resp = self.client.get('/static/css/landing.css')
        try:
            self.assertEqual(css_resp.status_code, 200)
        finally:
            css_resp.close()

    def test_landing_preserves_search_and_resource_filter_hooks(self):
        html = self.client.get('/').get_data(as_text=True)
        self.assertIn('action="/careers"', html)
        self.assertIn('id="hero-career-search"', html)
        self.assertIn('data-resource-filter="all"', html)

    def test_landing_navbar_for_guest_student_and_admin(self):
        guest_html = self.client.get('/').get_data(as_text=True)
        self.assertIn('cp-landing-nav', guest_html)
        self.assertIn('Student Login', guest_html)
        self.assertIn('Get Started', guest_html)

        with self.client.session_transaction() as sess:
            sess['uid'] = 999
            sess['name'] = 'Alex Student'
            sess['role'] = 'student'
        stu_html = self.client.get('/').get_data(as_text=True)
        self.assertIn('cp-landing-nav', stu_html)
        self.assertIn('/student', stu_html)
        self.assertIn('/assess', stu_html)
        self.assertIn('/roadmap', stu_html)

        with self.client.session_transaction() as sess:
            sess['uid'] = 1
            sess['name'] = 'Administrator'
            sess['role'] = 'admin'
        adm_html = self.client.get('/').get_data(as_text=True)
        self.assertIn('cp-landing-nav', adm_html)
        self.assertIn('/admin', adm_html)
        self.assertIn('/admin/career', adm_html)
        self.assertIn('/admin/question', adm_html)

    def test_landing_handles_empty_courses_gracefully(self):
        with cp_app.app.test_request_context('/'):
            html = cp_app.render_template(
                'home.html',
                total_careers=0,
                total_alt_titles=0,
                cat_counts=[],
                sample_careers={'rows': [], 'skills_map': {}},
                skills=[],
                courses=[],
                resource_skills=[],
            )
        self.assertIn('No courses available in the database yet.', html)
        self.assertIn('id="learning-resources"', html)
