# CareerPath Site-Wide Dark Gallery UI — Design Spec

**Date:** 2026-12-17  
**Scope:** All templates and shared stylesheet (`templates/base.html`, `static/css/style.css`, `templates/login.html`, `templates/register.html`, `templates/careers/*.html`, `templates/student/*.html`, `templates/admin/*.html`)  
**Style Reference:** `c:\Users\abnv0\Downloads\DESIGN.md`

---

## 1. Intent & Scope

Extend the dark "midnight gallery" design system from the landing page across every route in CareerPath (`login`, `register`, `careers`, `career_detail`, `student/*`, and `admin/*`) so the entire application shares one cohesive visual language, while keeping every route, form, assessment, TF-IDF roadmap, and admin tool working identically.

## 2. Design Decisions

- **Unified Shared Shell (`base.html` + `style.css`):**
  - Set `data-bs-theme="dark"` on `<html>` in `templates/base.html`.
  - Load `DM Serif Display`, `Inter` (300/400/500), and `Roboto Mono` (400/500) globally in `base.html`.
  - Use the sticky frosted-glass dark navbar (`rgba(15,16,17,0.72)` + `backdrop-filter: blur(24px)`) and dark Abyss footer (`#090a0b`) across all pages, keeping full role-aware links for logged-in students and admins.
  - Consolidate `DESIGN.md` surface tokens (`#0f1011` Obsidian canvas, `#090a0b` Abyss, `#2e2e2e` Graphite cards, `#3f4041` Steel hover, `#cacaca` Silver inverted accents, `#ffffff` pure CTA, `#f5f5f7` Cloud headings, `#9f9fa0` Ash body, `#6a6b6b` Fog, `#000000` Void inputs, `#00b3dd` Cyan Signal for progress/readiness data bars) inside `static/css/style.css`.
  - Keep `static/css/landing.css` for landing-only hero/showcase/chromatic-tile layouts so `home.html` stays unchanged visually.
- **Bootstrap & Utility Compatibility:**
  - Override Bootstrap light-only utility classes (`bg-light`, `bg-white`, `text-bg-light`, `text-dark`, `form-control`, `form-select`, `table`, `pagination`) inside `style.css` AND clean up inline light hex/variable overrides across inner templates so no dark-text-on-dark-background or glaring white-box regressions appear.
  - Style `cp-status-met`, `cp-status-weak`, `cp-status-missing`, and `cp-status-pending` for legible dark-mode contrast.
- **All Inner Pages Updated:**
  - **Auth (`login.html`, `register.html`):** Dark Sky Atmosphere / Abyss left visual panel, dark SVG illustration, Graphite form card, `#000000` input groups, white primary submit CTA.
  - **Careers (`careers/directory.html`, `careers/detail.html`):** Abyss banner, `#000000` filter bar, Graphite cards, dark pagination, clean data tables, dark search-alias tags.
  - **Student Workspace (`student/*.html`):** Graphite banners/stat cards, dark skill-check and MCQ option cards, Cyan Signal progress bars, dark results/roadmap tables and course cards.
  - **Admin Portal (`admin/*.html`):** Graphite stat cards, dark tables (`#090a0b` header, `#2e2e2e` rows, `#3f4041` hover), dark add/edit forms and skill mapping rows.
