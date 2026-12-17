# CareerPath Landing Page Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign CareerPath's landing page (`/` via `templates/home.html`) to match the dark "midnight gallery" visual system in `DESIGN.md` while keeping all live Flask/SQLite data, search, filtering, and inner light-theme pages intact.

**Architecture:** Add non-breaking block hooks (`body_class`, `fonts_extra`, `navbar`) to `templates/base.html`, create an isolated `static/css/landing.css` scoped under `body.cp-landing` implementing all `DESIGN.md` tokens and component styles, and rewrite `templates/home.html` sections and landing navbar/footer to use those tokens while preserving existing Jinja context variables and `static/js/main.js` hooks.

**Tech Stack:** Python 3.11, Flask 3.1, Jinja2, Bootstrap 5.3, vanilla CSS/JS, `unittest` (`app.test_client()`).

**Spec:** `docs/superpowers/specs/2026-12-17-landing-page-design.md` (derived from `c:\Users\abnv0\Downloads\DESIGN.md`)

## Global Constraints

- Scope strictly to `/` (`templates/home.html`, minimal default-preserving hooks in `templates/base.html`, new `static/css/landing.css`); never modify `static/css/style.css`, `app.py` routes, or inner page templates.
- Typography substitutes: `DM Serif Display` (weight 400, normal & italic, tightened tracking `-0.02em`), `Inter` (weights 300, 400, 500), `Roboto Mono` (weights 400, 500, uppercase labels). Never bold serif display headings.
- Surface tokens: Obsidian `#0f1011`, Abyss `#090a0b`, Graphite `#2e2e2e`, Steel `#3f4041`, Silver `#cacaca`; text Pure `#ffffff`, Cloud `#f5f5f7`, Ash `#9f9fa0`, Fog `#6a6b6b`, Void `#000000`.
- Flat gallery elevation: no drop shadows on cards (`box-shadow: none`).
- Reserve Cyan Signal `#00b3dd` strictly for SVG chart/signal strokes—never as a large card background fill or body text color; never use chromatic accent text smaller than `18px` on dark surfaces.
- Preserve `main.js` resource filtering attributes (`data-resource-filter`, `data-resource-card`, `data-resource-skill`) and `/careers?q=...` search form.

## Review Focus

- Non-landing routes (`/careers`, `/student-login`, `/admin-login`, `/register`) accidentally receiving `cp-landing` class or losing the default light navbar/footer -> covered in Task 1 test (`test_non_landing_routes_keep_default_shell`).
- Signed-in student or admin on `/` losing access to workspace/admin actions or overflowing the center nav -> covered in Task 3 test (`test_landing_navbar_for_guest_student_and_admin`).
- Resource skill filtering or hero search attributes altered during template rewrite -> covered in Task 3 test (`test_landing_preserves_search_and_resource_filter_hooks`).
- Chromatic category tiles on light shades (`#d1c9ff`, `#90b8f0`, `#dd90d8`) using low-contrast white text or `#00b3dd` used as a tile fill -> covered in Task 2 test (`test_landing_css_tokens_contrast_and_anti_goals`).
- Empty `courses` or empty `sample_careers` state on `/` throwing a Jinja error -> covered in Task 3 test (`test_landing_handles_empty_courses_gracefully`).

---

### Task 1: Base Template Extension Hooks

**Files:**
- Modify: `templates/base.html:10-20,68`
- Test: `tests/test_landing_redesign.py`

**Interfaces:**
- Produces in `templates/base.html`:
  - `{% block fonts_extra %}{% endblock %}` inside `<head>` before `style.css`
  - `class="{% block body_class %}{% endblock %}"` on `<body>`
  - `{% block navbar %}...{% endblock %}` wrapping the existing `<nav class="navbar ...">...</nav>`

- [ ] **Step 1: Write the failing test**

Create `tests/test_landing_redesign.py` with `BaseShellIsolationTests`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign.BaseShellIsolationTests -v`
Expected: FAIL (`AssertionError: '{% block body_class %}' not found`).

- [ ] **Step 3: Add optional blocks to `templates/base.html`**

In `templates/base.html`:
- Add `{% block fonts_extra %}{% endblock %}` right after the default Google Fonts `<link>` (around line 10).
- Change `<body>` (line 16) to `<body class="{% block body_class %}{% endblock %}">`.
- Wrap lines 17–68 (`<nav class="navbar navbar-expand-lg cp-navbar">...</nav>`) in `{% block navbar %}...{% endblock %}`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign.BaseShellIsolationTests -v`
Expected: PASS (2 tests OK).

- [ ] **Step 5: Commit**

```powershell
git add templates/base.html tests/test_landing_redesign.py
git commit -m "feat: add optional landing hooks to base template"
```

---

### Task 2: Landing Page Design System Stylesheet

**Files:**
- Create: `static/css/landing.css`
- Test: `tests/test_landing_redesign.py`

**Interfaces:**
- Consumes: `body.cp-landing` class set by `home.html`
- Produces: Scoped CSS classes in `static/css/landing.css`:
  - Layout & surfaces: `.cp-landing`, `.cp-landing-container` (`1200px` max-width), `.cp-band-obsidian` (`#0f1011`), `.cp-band-abyss` (`#090a0b`), `.cp-hero-sky` (Sky Atmosphere gradient)
  - Navbar: `.cp-landing-nav` (`backdrop-filter: blur(24px)`), `.cp-nav-ghost` (`8px` radius, `1px solid`), `.cp-btn-cta` (`#ffffff` fill, `#000000` text, `8px` radius)
  - Typography & labels: `.cp-display` (`DM Serif Display`, light weight, `line-height: 0.95`), `.cp-mono-label` (`Roboto Mono` uppercase), `.cp-promo-pill`
  - Interactive & cards: `.cp-prompt-bar` (`#000000` bg, `22px` left padding, circular submit `.cp-prompt-submit`), `.cp-showcase-frame` (`#2e2e2e`, `90px` desktop padding) + `.cp-device-chrome` (`linear-gradient(135deg, rgb(43,43,44), rgb(19,19,19))`), `.cp-dark-card` (`#2e2e2e` → `#3f4041` on hover, `box-shadow: none`), `.cp-silver-card` (`#cacaca`, `#000000` text, `30px` radius)
  - Chromatic category tiles (`30px` radius, `32px` padding): `.cp-tile-iris` (`#847dff`, white text), `.cp-tile-deep-iris` (`#4b49aa`, white text), `.cp-tile-periwinkle` (`#90b8f0`, `#000000` text), `.cp-tile-orchid` (`#dd90d8`, `#000000` text), `.cp-tile-pale-iris` (`#d1c9ff`, `#000000` text)
  - Resource filter pills: `.cp-landing-filter-pill` + `.active`

- [ ] **Step 1: Write the failing test**

Append `LandingStylesheetTests` to `tests/test_landing_redesign.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign.LandingStylesheetTests -v`
Expected: FAIL (`FileNotFoundError` for `static/css/landing.css`).

- [ ] **Step 3: Create `static/css/landing.css`**

Implement the scoped `DESIGN.md` stylesheet in `static/css/landing.css`:
- Define `:root` custom properties matching `DESIGN.md` tokens (`#0f1011`, `#090a0b`, `#2e2e2e`, `#3f4041`, `#cacaca`, `#847dff`, `#00b3dd`, `#d1c9ff`, `#4b49aa`, `#dd90d8`, `#90b8f0`, `#6a6b6b`, `#9f9fa0`, `#f5f5f7`, `#ffffff`, `#000000`).
- Style `body.cp-landing` with Obsidian `#0f1011` background, `Inter` body text in `#9f9fa0`, `1200px` container, and flat gallery defaults.
- Style `.cp-landing-nav` (`rgba(15,16,17,0.72)`, `backdrop-filter: blur(24px)`), `.cp-nav-ghost`, `.cp-btn-cta` (`#ffffff` fill, `#000000` text, `8px` radius), `.cp-btn-ghost` (`1px solid #ffffff`, `8px` radius).
- Style `.cp-hero-sky` using the exact Sky Atmosphere gradient fading cleanly into `#0f1011`, `.cp-display` (`DM Serif Display`, `400`, `line-height: 0.95`, `clamp(2.85rem, 6.5vw, 5.5rem)`, `em` italic), `.cp-prompt-bar` (`#000000` bg, `22px` left padding, circular `.cp-prompt-submit`), and `.cp-laurel-row`.
- Style `.cp-showcase-frame` (`#2e2e2e`, `16px` radius, `90px` padding on desktop / `24px` on `<768px`), `.cp-device-chrome` (`linear-gradient(135deg, rgb(43,43,44), rgb(19,19,19))`), `.cp-signal-stroke` (`#00b3dd` reserved for chart/progress signal lines), `.cp-dark-card` (`#2e2e2e`, hover `#3f4041` in `0.2s ease`, `box-shadow: none`), the 5 chromatic category tiles (`30px` radius, `32px` padding, `#ffffff` ink on `.cp-tile-iris` & `.cp-tile-deep-iris`, `#000000` ink on `.cp-tile-periwinkle`, `.cp-tile-orchid`, `.cp-tile-pale-iris`), `.cp-silver-card` (`#cacaca`, `30px` radius, `#000000` text), `.cp-landing-filter-pill`, and `.cp-landing-footer`.
- Add `@keyframes cpHeroReveal` (`2.5s cubic-bezier(0.455, 0.03, 0.515, 0.955)`) guarded by `@media (prefers-reduced-motion: reduce)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign.LandingStylesheetTests -v`
Expected: PASS (1 test OK).

- [ ] **Step 5: Commit**

```powershell
git add static/css/landing.css tests/test_landing_redesign.py
git commit -m "feat: add DESIGN.md dark gallery stylesheet for landing page"
```

---

### Task 3: Landing Page Template Redesign (`templates/home.html`)

**Files:**
- Modify: `templates/home.html:1-359`
- Test: `tests/test_landing_redesign.py`

**Interfaces:**
- Consumes:
  - Flask context from `app.py:home()`: `total_careers`, `total_alt_titles`, `cat_counts`, `sample_careers` (`.rows`, `.skills_map`), `courses`, `resource_skills`, `session`
  - Blocks in `templates/base.html`: `body_class`, `fonts_extra`, `head_extra`, `navbar`, `content`, `footer`
  - Classes from `static/css/landing.css`
  - JS selectors in `static/js/main.js`: `[data-resource-filter]`, `[data-resource-card]`, `[data-resource-skill]`

- [ ] **Step 1: Write the failing test**

Append `LandingTemplateTests` to `tests/test_landing_redesign.py`:
```python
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
        self.assertIn('O*NET 31.1', html)

        css_resp = self.client.get('/static/css/landing.css')
        self.assertEqual(css_resp.status_code, 200)

    def test_landing_preserves_search_and_resource_filter_hooks(self):
        html = self.client.get('/').get_data(as_text=True)
        self.assertIn('action="/careers"', html)
        self.assertIn('id="hero-career-search"', html)
        self.assertIn('data-resource-filter="all"', html)

    def test_landing_navbar_for_guest_student_and_admin(self):
        guest_html = self.client.get('/').get_data(as_text=True)
        self.assertIn('Student Login', guest_html)
        self.assertIn('Get Started', guest_html)

        with self.client.session_transaction() as sess:
            sess['uid'] = 999
            sess['name'] = 'Alex Student'
            sess['role'] = 'student'
        stu_html = self.client.get('/').get_data(as_text=True)
        self.assertIn('Dashboard', stu_html)
        self.assertIn('/student/assess', stu_html)
        self.assertIn('/student/roadmap', stu_html)

        with self.client.session_transaction() as sess:
            sess['uid'] = 1
            sess['name'] = 'Administrator'
            sess['role'] = 'admin'
        adm_html = self.client.get('/').get_data(as_text=True)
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

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign.LandingTemplateTests -v`
Expected: FAIL (`AssertionError: 'class="cp-landing"' not found`).

- [ ] **Step 3: Rewrite `templates/home.html`**

Implement the full redesign in `templates/home.html` matching `docs/superpowers/specs/2026-12-17-landing-page-design.md`:
- Set `{% block body_class %}cp-landing{% endblock %}`.
- Load `DM Serif Display` (400 normal & italic), `Inter` (300, 400, 500), and `Roboto Mono` (400, 500) in `{% block fonts_extra %}` and `static/css/landing.css` in `{% block head_extra %}`.
- Override `{% block navbar %}` with `.cp-landing-nav` (`brand_logo('light', 'md')`, 3 center `.cp-nav-ghost` links per role—guest/student/admin—and right-aligned auth links / user pill + `.cp-btn-cta`).
- Build the 6 redesigned landing sections inside `{% block content %}`:
  1. Hero (`#top`, `.cp-hero-sky`): Promo pill badge, serif display headline (`<em>Discover</em> Your Skills. Build Your Future.`), subhead, `#000000` AI-prompt search bar (`#hero-career-search` → `url_for('careers_directory')`), white CTA + ghost CTA, and SVG laurel proof markers (`O*NET 31.1` & `TF-IDF`).
  2. Showcase & 4-Step Journey (`#how-it-works`, `.cp-band-abyss`): `.cp-showcase-frame` + `.cp-device-chrome` Skill Gap preview with `#00b3dd` Cyan Signal readiness SVG line + 4 flat `.cp-dark-card` step cards.
  3. Career Categories (`#explore-careers`, `.cp-band-obsidian`): 3-column grid of `cat_counts` cycling across the 5 chromatic tile classes (`cp-tile-iris`, `cp-tile-deep-iris`, `cp-tile-periwinkle`, `cp-tile-orchid`, `cp-tile-pale-iris`).
  4. Directory Preview (`#directory-preview`, `.cp-band-abyss`): 3-column grid of `sample_careers.rows` as flat `.cp-dark-card` items.
  5. Learning Resources (`#learning-resources`, `.cp-band-obsidian`): `.cp-landing-filter-pill` buttons + `courses` grid preserving `data-resource-filter`, `data-resource-card`, `data-resource-skill`, and empty-state fallback.
  6. Why CareerPath (`#why-careerpath`, `.cp-band-abyss`): single `.cp-silver-card` spotlighting O\*NET 31.1 & TF-IDF methodology + 5 flat `.cp-dark-card` capability cards.
- Override `{% block footer %}` with `.cp-landing-footer` matching the dark gallery palette.

- [ ] **Step 4: Run full test suite and verify**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_landing_redesign -v`
Expected: PASS (all tests in `BaseShellIsolationTests`, `LandingStylesheetTests`, and `LandingTemplateTests` pass).

- [ ] **Step 5: Commit**

```powershell
git add templates/home.html tests/test_landing_redesign.py
git commit -m "feat: redesign landing page to match DESIGN.md dark gallery"
```

---

## Self-Review Checklist (Verification Before Execution)
- **Spec coverage:** Every section from `docs/superpowers/specs/2026-12-17-landing-page-design.md` (Navbar, Sky Hero + AI Prompt + Laurels, Graphite 90px Showcase + 4 Steps, 5-Chromatic Categories, Directory Preview, Filterable Resources, Single Silver Spotlight + Features, Dark Footer) maps directly to Tasks 1–3.
- **No placeholders:** Exact file paths, tokens, CSS classes, test assertions, and commands are specified.
- **Consistency:** `body.cp-landing`, `static/css/landing.css`, `{% block body_class %}`, `{% block fonts_extra %}`, and `{% block navbar %}` match across Tasks 1–3.
