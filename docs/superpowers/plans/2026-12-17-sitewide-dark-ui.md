# CareerPath Site-Wide Dark Gallery UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Apply the dark "midnight gallery" UI from `DESIGN.md` consistently across all CareerPath pages (`base.html`, `style.css`, auth, careers directory/detail, student workspace, and admin portal) while keeping `home.html` intact and all functionality working.

**Architecture:** Upgrade `templates/base.html` and `static/css/style.css` to the `DESIGN.md` dark palette (`data-bs-theme="dark"`, `DM Serif Display` + `Inter` + `Roboto Mono`, frosted-glass dark navbar, dark footer, flat Graphite cards, `#000000` inputs, white-on-black CTAs), then clean up inline light styles across the 14 inner templates in two cohesive batches (Auth+Careers, Student+Admin).

**Tech Stack:** Python 3.11, Flask 3.1, Jinja2, Bootstrap 5.3 (`data-bs-theme="dark"`), vanilla CSS/JS, `unittest` (`app.test_client()`).

**Spec:** `docs/superpowers/specs/2026-12-17-sitewide-dark-ui-design.md`

## Global Constraints

- Preserve every Flask route, form field `name`/`id`, CSRF/session check, `static/js/main.js` hook, and `admin/dashboard.html` inline skill-filter JS.
- Keep `templates/home.html` and `static/css/landing.css` visually consistent (no regressions on `/`).
- Follow `DESIGN.md` tokens: Obsidian `#0f1011`, Abyss `#090a0b`, Graphite `#2e2e2e`, Steel `#3f4041`, Silver `#cacaca`, Cloud `#f5f5f7`, Ash `#9f9fa0`, Fog `#6a6b6b`, Pure `#ffffff`, Void `#000000`, Cyan Signal `#00b3dd` (for progress/signal indicators only).
- Flat gallery aesthetic: `box-shadow: none` on cards; differentiate surfaces via `#090a0b` / `#0f1011` / `#2e2e2e` / `#3f4041`.
- Accessible contrast on all dark surfaces: zero leftover inline `#f5f7ff`, `#ffffff` card fills with light text, or `var(--cp-navy-deep)` dark-ink text on dark cards.

## Review Focus

- Auth pages (`login.html`, `register.html`) having dark text inside `#000000` input groups or light SVG panels clashing with Obsidian -> covered in Task 2 test (`test_auth_pages_dark_theme_and_forms`).
- Careers directory & detail (`careers/directory.html`, `careers/detail.html`) breaking pagination, category/skill filters, or leaving `var(--cp-navy-deep)` dark text on dark cards -> covered in Task 2 test (`test_careers_pages_dark_theme_and_filters`).
- Student routes (`/student`, `/setup`, `/assess`, `/test/<id>`, `/results`, `/roadmap`) breaking form submissions or leaving `#f5f7ff` / `bg-white` light boxes -> covered in Task 3 test (`test_student_workspace_routes_render_dark_theme`).
- Admin routes (`/admin`, `/admin/career`, `/admin/course`, `/admin/question`) breaking inline filter JS or table readability -> covered in Task 3 test (`test_admin_routes_render_dark_theme`).
- Landing page (`/`) regressing after `base.html` / `style.css` changes -> covered in Task 1 + full suite (`tests.test_landing_redesign`).

---

### Task 1: Unify Shared Shell (`templates/base.html`) and Global Stylesheet (`static/css/style.css`)

**Files:**
- Modify: `templates/base.html:1-129`
- Modify: `static/css/style.css:1-600`
- Test: `tests/test_sitewide_dark_ui.py`

**Interfaces:**
- Produces in `templates/base.html`: `<html lang="en" data-bs-theme="dark">`, global Google Fonts (`DM Serif Display`, `Inter`, `Roboto Mono`), dark glassmorphic `.cp-navbar` (keeping all role-aware nav items for student/admin/guest), dark `.cp-footer`, and preserved optional blocks (`body_class`, `fonts_extra`, `head_extra`, `navbar`, `content`, `footer`, `scripts_extra`).
- Produces in `static/css/style.css`: `DESIGN.md` tokens, `.cp-card`, `.cp-page-banner`, `.cp-stat-card`, `.cp-auth-wrap`, `.cp-auth-visual`, `.cp-auth-form-panel`, `.cp-auth-card`, `.cp-table`, `.cp-status-*`, `.cp-skill-check-card`, `.cp-option-label`, `.btn-cp-primary`, `.btn-cp-teal`, `.btn-cp-outline`, `.cp-dark-inset`, `.cp-mono-label`, and dark-safe overrides for `.bg-light`, `.bg-white`, `.text-bg-light`, `.text-dark`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_sitewide_dark_ui.py` with `SharedDarkShellTests`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_sitewide_dark_ui.SharedDarkShellTests -v`
Expected: FAIL (`AssertionError: 'data-bs-theme="dark"' not found`).

- [ ] **Step 3: Update `templates/base.html` and `static/css/style.css`**

- In `templates/base.html`:
  - Add `data-bs-theme="dark"` on `<html>`.
  - Load `DM Serif Display` (400 normal/italic), `Inter` (300/400/500/600), and `Roboto Mono` (400/500) in `<head>`.
  - Update default navbar brand call to `brand_logo('light', 'md')`, use dark glassmorphic `.cp-navbar` styling, keep all student/admin/guest nav items intact, and keep `Get Started` using `btn-cp-primary` (white-on-black).
- In `static/css/style.css`:
  - Replace the light indigo/slate palette with `DESIGN.md` tokens (`#0f1011` canvas, `#090a0b` footer/abyss, `#2e2e2e` Graphite cards, `#3f4041` Steel hover, `#cacaca` Silver inverted accents, `#ffffff` pure, `#f5f5f7` Cloud, `#9f9fa0` Ash, `#6a6b6b` Fog, `#000000` Void inputs, `#00b3dd` Cyan Signal).
  - Style `h1..h6` with `DM Serif Display` weight `400` and `#f5f5f7` Cloud; `.cp-mono-label` with `Roboto Mono` uppercase.
  - Style `.btn-cp-primary` & `.btn-cp-teal` cleanly (`.btn-cp-primary`: `#ffffff` fill / `#000000` text / `8px` radius; `.btn-cp-outline`: transparent / `1px solid rgba(255,255,255,0.28)` / `#ffffff` text).
  - Style `.cp-card`, `.cp-stat-card`, `.cp-page-banner` (Graphite/Abyss with subtle Sky Atmosphere gradient), `.cp-auth-*` (`#0f1011` / `#090a0b` / `#2e2e2e`), `.form-control`/`.form-select` (`#000000` fill, `#f5f5f7` text, `rgba(255,255,255,0.16)` border), `.cp-table`, `.cp-skill-check-card`, `.cp-option-label`, `.cp-status-*`, `.cp-progress-bar` (`#00b3dd`), and dark-safe overrides for Bootstrap utilities (`.bg-light`, `.bg-white`, `.text-bg-light`, `.text-dark`, `.text-muted`, `.input-group-text`, `.pagination`).

- [ ] **Step 4: Run tests to verify pass**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_sitewide_dark_ui.SharedDarkShellTests tests.test_landing_redesign -v`
Expected: PASS (all tests OK).

- [ ] **Step 5: Commit**

```powershell
git add templates/base.html static/css/style.css tests/test_sitewide_dark_ui.py
git commit -m "feat: unify shared base template and style.css onto DESIGN.md dark theme"
```

---

### Task 2: Update Auth and Careers Templates (`login.html`, `register.html`, `careers/directory.html`, `careers/detail.html`)

**Files:**
- Modify: `templates/login.html`
- Modify: `templates/register.html`
- Modify: `templates/careers/directory.html`
- Modify: `templates/careers/detail.html`
- Test: `tests/test_sitewide_dark_ui.py`

**Interfaces:**
- Consumes: `DESIGN.md` tokens & classes from `static/css/style.css` (`cp-auth-wrap`, `cp-card`, `cp-mono-label`, `btn-cp-primary`, `btn-cp-outline`, `cp-dark-inset`)
- Preserves: `#reg-password`, `#reg-confirm-password`, `#confirm-password-feedback`, `[data-toggle-password]`, `/careers` search/filter form, `/careers/<id>/select` action.

- [ ] **Step 1: Write the failing test**

Append `AuthAndCareersDarkTests` to `tests/test_sitewide_dark_ui.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_sitewide_dark_ui.AuthAndCareersDarkTests -v`
Expected: FAIL (`AssertionError: 'bg-light' unexpectedly found`).

- [ ] **Step 3: Update `login.html`, `register.html`, `careers/directory.html`, and `careers/detail.html`**

- Remove `bg-light`, `text-dark`, `text-bg-light`, and inline `var(--cp-navy-deep)` / `var(--cp-indigo)` colors across all 4 files; replace with dark gallery surface classes (`.cp-dark-inset`, `.cp-skill-pill`, `.cp-mono-label`) and crisp white/Cloud headings.
- Update the inline SVG preview in `templates/login.html` to dark Graphite/Obsidian cards with `#00b3dd` Cyan Signal line instead of `#FFFFFF` white cards.

- [ ] **Step 4: Run tests to verify pass**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_sitewide_dark_ui -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add templates/login.html templates/register.html templates/careers/directory.html templates/careers/detail.html tests/test_sitewide_dark_ui.py
git commit -m "feat: apply DESIGN.md dark gallery UI to auth and careers pages"
```

---

### Task 3: Update Student Workspace and Admin Portal Templates (`student/*.html`, `admin/*.html`)

**Files:**
- Modify: `templates/student/dashboard.html`, `templates/student/setup.html`, `templates/student/assess.html`, `templates/student/test.html`, `templates/student/results.html`, `templates/student/roadmap.html`
- Modify: `templates/admin/dashboard.html`, `templates/admin/add_career.html`, `templates/admin/add_course.html`, `templates/admin/add_question.html`
- Test: `tests/test_sitewide_dark_ui.py`

**Interfaces:**
- Consumes: `static/css/style.css` dark classes (`cp-card`, `cp-page-banner`, `cp-stat-card`, `cp-dark-inset`, `cp-table`, `cp-status-*`, `cp-skill-check-card`, `cp-option-label`, `cp-mono-label`)
- Preserves: all form inputs/routes (`/setup`, `/test/<sid>`, `/progress/<cid>`, `/admin/skill`, `/admin/career`, `/admin/career/<cid>/edit`, `/admin/career/<cid>/toggle`, `/admin/course`, `/admin/question`) and `#admin-skill-filter` JS.

- [ ] **Step 1: Write the failing test**

Append `StudentAndAdminDarkTests` to `tests/test_sitewide_dark_ui.py`:
```python
class StudentAndAdminDarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.init()
        cp_app.app.config['TESTING'] = True

    def setUp(self):
        self.client = cp_app.app.test_client()

    def test_student_workspace_routes_render_dark_theme(self):
        with self.client.session_transaction() as sess:
            sess['uid'] = 999
            sess['name'] = 'Alex Student'
            sess['role'] = 'student'
        for path in ('/student', '/setup', '/assess', '/results', '/roadmap'):
            resp = self.client.get(path, follow_redirects=True)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertNotIn('bg-light', html)
            self.assertNotIn('bg-white', html)
            self.assertNotIn('#f5f7ff', html)
            self.assertNotIn('var(--cp-indigo)', html)

    def test_admin_routes_render_dark_theme(self):
        with self.client.session_transaction() as sess:
            sess['uid'] = 1
            sess['name'] = 'Administrator'
            sess['role'] = 'admin'
        for path in ('/admin', '/admin/career', '/admin/course', '/admin/question'):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertNotIn('bg-light', html)
            self.assertNotIn('text-bg-light', html)
            self.assertNotIn('var(--cp-indigo)', html)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\venv\Scripts\python.exe -m unittest tests.test_sitewide_dark_ui.StudentAndAdminDarkTests -v`
Expected: FAIL (`AssertionError: 'bg-light' unexpectedly found`).

- [ ] **Step 3: Clean up light classes and inline styles across `templates/student/*.html` and `templates/admin/*.html`**

Replace `bg-light`, `bg-white`, `text-bg-light`, `text-dark`, `style="background: #f5f7ff;"`, and `style="color: var(--cp-indigo);"` across the 10 templates with `.cp-dark-inset`, `.cp-skill-pill`, `.cp-mono-label`, and `.text-white` / `.text-info` (for `#00b3dd` data/numbers only where appropriate) while keeping all form controls, names, and JS hooks intact.

- [ ] **Step 4: Run full test suite (`tests.test_sitewide_dark_ui` + `tests.test_landing_redesign`)**

Run: `.\venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: PASS (all tests across both test files pass with zero warnings).

- [ ] **Step 5: Commit**

```powershell
git add templates/student/ templates/admin/ tests/test_sitewide_dark_ui.py
git commit -m "feat: apply DESIGN.md dark gallery UI across student and admin pages"
```
