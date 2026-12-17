# CareerPath Landing Page Redesign — Design Spec

**Date:** 2026-12-17  
**Scope:** Landing page only (`/` route, `templates/home.html`, minimal block hooks in `templates/base.html`, new `static/css/landing.css`)  
**Style Reference:** `c:\Users\abnv0\Downloads\DESIGN.md` ("midnight gallery of quiet wealth")

---

## 1. Intent & Why

Transform CareerPath's public landing page (`/`) from its current light indigo/teal marketing layout into the dark, editorial "midnight gallery" aesthetic specified in `DESIGN.md`—near-black canvases, whisper-light serif headlines with an italic accent word, uppercase `Roboto Mono` micro-labels, white-on-black primary CTAs, frosted-glass top navigation, full-bleed chromatic category tiles, a Graphite device showcase, and a single Silver inverted spotlight card—while keeping all live database-driven content (`total_careers`, `total_alt_titles`, `cat_counts`, `sample_careers`, `courses`, `resource_skills`, and session-aware navigation) working seamlessly.

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- Apply `DESIGN.md` color tokens, surface hierarchy (`#0f1011` → `#090a0b` → `#2e2e2e` → `#cacaca`), 3-voice typography, radii, layout spacing (`1200px` max container, `80px` section gap), and restrained motion (`0.2s ease` state transitions, `2.5s` hero reveal) to the landing page.
- Redesign all sections of `templates/home.html` (Hero, How CareerPath Works / Showcase, Career Categories, Directory Preview, Learning Resources, Why CareerPath, plus landing Navbar and Footer).
- Keep all existing routes, search submission (`/careers?q=...`), resource skill filtering (`static/js/main.js`), and Student/Admin/Auth links functional.

### Non-Goals
- Modifying inner pages (`/careers`, `/careers/<id>`, `/login`, `/admin-login`, `/register`, `/student/*`, `/admin/*`).
- Modifying `static/css/style.css`, `app.py` routes, or database queries.

### Anti-Goals
- Do not bold display serif headings (`font-weight: 300`/`400` light editorial feel only).
- Do not apply drop shadows to cards (`box-shadow: none`; differentiate by surface color step only).
- Do not use Cyan Signal (`#00b3dd`) as a large card background fill or body text color (reserve strictly for chart/data signal strokes).
- Do not use chromatic colors on text smaller than `18px` on dark surfaces.
- Do not add decorative gradients to text, buttons, or feature cards.

## 3. Constraints

- **Typography substitution:** `Lyon Display` and `Suisse Int'l` are commercial fonts. Load free Google Fonts substitutes explicitly permitted by `DESIGN.md`:
  - Display serif: `DM Serif Display` (weight `400`, normal & italic, tightened letter-spacing `-0.02em`)
  - UI sans: `Inter` (weights `300`, `400`, `500`)
  - Monospace labels: `Roboto Mono` (weights `400`, `500`, uppercase)
- **CSS isolation:** Inner templates depend on `static/css/style.css`. Landing styles must live in `static/css/landing.css` scoped under `body.cp-landing` so non-landing routes are unaffected.
- **JS compatibility:** Preserve `data-resource-filter` and `data-resource-card` attributes used by `static/js/main.js`.

## 4. Approaches Considered

1. **Dedicated `static/css/landing.css` + thin block hooks in `templates/base.html` (Selected)**
   - Add optional `{% block body_class %}{% endblock %}`, `{% block navbar %}...{% endblock %}`, and `{% block fonts_extra %}{% endblock %}` in `base.html` (defaulting to existing markup so every other page renders identically).
   - `home.html` sets `body_class` to `cp-landing`, overrides `navbar` and `footer` for the dark glassmorphic bar and dark footer, and loads `landing.css` via `head_extra`.
   - *Why chosen:* Clean isolation, zero regression risk for inner pages, retains shared flash alerts and Bootstrap JS, and makes future dark-theme expansion straightforward.
2. **Standalone `home.html` without extending `base.html`**
   - *Rejected:* Duplicates flash messages, session logic, and script tags.
3. **Modifying `static/css/style.css` directly**
   - *Ruled out:* Bleeds dark tokens into light-theme inner pages.

## 5. Section-by-Section Design

### Tokens & Surfaces (`static/css/landing.css`)
- **Canvas & Surfaces:** `--color-obsidian: #0f1011`, `--color-abyss: #090a0b`, `--color-graphite: #2e2e2e`, `--color-steel: #3f4041`, `--color-silver: #cacaca`.
- **Text:** `--color-pure: #ffffff`, `--color-cloud: #f5f5f7`, `--color-ash: #9f9fa0`, `--color-fog: #6a6b6b`, `--color-void: #000000`.
- **Chromatic Category Surfaces:** `--color-iris-gleam: #847dff`, `--color-deep-iris: #4b49aa`, `--color-periwinkle: #90b8f0`, `--color-orchid-bloom: #dd90d8`, `--color-pale-iris: #d1c9ff`.
- **Data Signal Accent:** `--color-cyan-signal: #00b3dd` (used only for SVG chart/progress signal lines in the showcase).

### Sticky Glassmorphic Navbar (`navbar` block in `home.html`)
- Sticky top bar with `background: rgba(15, 16, 17, 0.72)`, `backdrop-filter: blur(24px)`, subtle bottom hairline `1px solid rgba(255, 255, 255, 0.08)`.
- Left: `brand_logo('light', 'md')`.
- Center: Always strictly 3 ghost-outline / glass nav buttons (`8px` radius, `1px solid rgba(255,255,255,0.45)`, `9px 12px` padding, uppercase `Roboto Mono` 12px) so the `1200px` bar never crowds or wraps (`992px+`):
  - **Guest:** `EXPLORE CAREERS`, `RESOURCES`, `METHODOLOGY`
  - **Signed-in Student *(builder/design call)*:** `EXPLORE CAREERS`, `ASSESSMENTS`, `ROADMAP` (with full 6-item workspace accessible via the right-side `Dashboard →` CTA)
  - **Signed-in Admin *(builder/design call)*:** `EXPLORE CAREERS`, `ADD CAREER`, `ADD QUESTION` (with full admin tools via the right-side `Admin →` CTA)
- Right: `Student Login` and `Admin Login` links in Ash (`#9f9fa0` → `#ffffff` on hover) + primary white CTA `Get Started →` (`#ffffff` fill, `#000000` text, `8px` radius, `12px 18px` padding). When logged in: user pill + `Dashboard →` (or `Admin →`) + `Logout`.

### Section 1: Atmospheric Sky Hero (`#0f1011` Canvas + Sky Atmosphere)
- Full-bleed Obsidian `#0f1011` section with a soft top/horizon backdrop using the exact `DESIGN.md` **Sky Atmosphere** gradient (`linear-gradient(rgb(15,16,17), rgb(19,29,39) 18%, rgb(26,71,136) 37%, rgb(64,138,193) 69%, rgb(64,138,193) 102%)` at subtle atmospheric opacity fading smoothly into `#0f1011`), giving open-sky depth without clutter.
- Centered layout (max-width `780px` hero stack inside `1200px` container):
  1. **Promo Eyebrow Badge:** `rgba(255,255,255,0.12)` fill, `1px solid rgba(255,255,255,0.15)` border, `9999px` radius, `10px 24px` padding, `Roboto Mono` 11–12px uppercase: `{{ total_careers }} OCCUPATIONS · {{ total_alt_titles }} TITLES · O*NET 31.1`.
  2. **Display Headline:** `DM Serif Display` (`clamp(2.8rem, 6.5vw, 5.5rem)`, ~80–88px desktop, `line-height: 0.95`, `#ffffff`): `<em>Discover</em> Your Skills. Build Your Future.`
  3. **Subhead:** `Inter` `18px` weight `300`, `#9f9fa0`, `max-width: 560px`, centered.
  4. **AI-Prompt-Style Career Search Bar (`GET /careers`):** `#000000` input bar (`8px` radius, `1px solid rgba(255,255,255,0.14)`, `8px 8px 8px 22px` padding, `#f5f5f7` text, `#9f9fa0` placeholder) paired with a circular (`100%` radius, `rgba(255,255,255,0.2)` fill) white-arrow submit button.
  5. **Action Row:** Primary white CTA (`Get Started →` or `Go to Dashboard →`, `#ffffff` fill, `#000000` text, `8px` radius) + Ghost Outline button (`Browse All {{ total_careers }} Careers`, `1px solid #ffffff`).
  6. **Authority Laurel Proof Row:** Minimal white SVG laurel-wreath emblems flanking `O*NET 31.1` and `TF-IDF` in `DM Serif Display` 18px + `Roboto Mono` 10px uppercase sub-labels (`OCCUPATION TAXONOMY`, `COURSE RANKING`).
- Subtle `2.5s cubic-bezier(0.455, 0.03, 0.515, 0.955)` hero entrance animation (respecting `prefers-reduced-motion`).

### Section 2: Product Showcase & Four-Step Flow (`#090a0b` Abyss)
- Centered header (`Roboto Mono` eyebrow `STRUCTURED JOURNEY`, serif `38px`–`56px` heading `*Map* Your Path in Four Steps`).
- **Graphite Showcase Module:** `#2e2e2e` outer card (`16px` radius, `90px` padding on desktop / `28px` on mobile) framing a dark-chrome (`linear-gradient(135deg, rgb(43,43,44), rgb(19,19,19))`) Obsidian UI frame showing a CareerPath Skill Gap & Roadmap preview (target occupation, Met/Weak/Missing bars, and `#00b3dd` Cyan Signal readiness sparkline/bar).
- **4 Step Cards** in a 4-column desktop / 2-column tablet grid (`12px` gap): flat `#0f1011` / `#2e2e2e` cards (`16px` radius, `32px` padding, no shadows), `Roboto Mono` `STEP 01`–`STEP 04` labels, minimal white monoline icons, serif titles, `#9f9fa0` descriptions.

### Section 3: Explore Career Categories (`#0f1011` Obsidian — Chromatic Feature Tiles)
- Section header (`EXPLORE DOMAINS` + `*Fifteen* Career Categories` + `Browse All {{ total_careers }} Careers →` ghost button).
- 3-column grid (`15px` gap) of full-bleed **Feature Category Cards** (`30px` border-radius, `32px` padding, no border, no shadow).
- Each tile cycles through the 5 non-Cyan chromatic surfaces from `DESIGN.md` with accessible foreground contrast:
  - Dark-text tiles (`#000000` / `rgba(0,0,0,0.75)`): Pale Iris (`#d1c9ff`), Periwinkle (`#90b8f0`), Orchid Bloom (`#dd90d8`)
  - White-text tiles (`#ffffff` / `rgba(255,255,255,0.86)`): Iris Gleam (`#847dff`), Deep Iris (`#4b49aa`)
- Tile content: minimal monoline SVG/Bootstrap icon, `Roboto Mono` uppercase occupation count (`{{ cnt }} OCCUPATIONS`), and `DM Serif Display` category title linking to `/careers?category=...`.

### Section 4: Directory Preview (`#090a0b` Abyss)
- Header (`DIRECTORY PREVIEW` + `Featured *Occupations*` + `Open Full Directory` ghost button).
- 3-column grid (`15px` gap) of the 12 `sample_careers.rows` cards: flat Graphite (`#2e2e2e`) surface (`16px` radius, `32px` padding, hover `#3f4041` in `0.2s ease`), `Roboto Mono` uppercase category + O*NET-SOC code, `#f5f5f7` serif title, `#9f9fa0` truncated description, monochrome dark skill pills (`L1–L5`), and `View Career →` text action.

### Section 5: Featured Learning Resources (`#0f1011` Obsidian)
- Centered/clean header (`CURATED EXTERNAL COURSES` + `*Learning* Resources`) and filter pill row (`All Skills` + `resource_skills`) preserving `data-resource-filter` attributes for `main.js`. Active filter pill uses `#ffffff` fill / `#000000` text; inactive uses `rgba(255,255,255,0.08)` with `1px solid rgba(255,255,255,0.16)` and `#f5f5f7` text.
- 3-column grid (`15px` gap) of flat Graphite (`#2e2e2e`) course cards (`data-resource-card`, `data-resource-skill`, `16px` radius, `32px` padding, hover `#3f4041`), `Roboto Mono` skill + level badges, `#f5f5f7` title, `#9f9fa0` description, platform name, and `View Course →` ghost button.

### Section 6: Why CareerPath & Silver Inverted Spotlight (`#090a0b` Abyss)
- Top/left **Silver Inverted Card** (`#cacaca` background, `30px` border-radius, `32px` padding, `#000000` text — single inverted contrast card on the page): serif `38px` headline (`Transparent *O*NET* & TF-IDF Methodology`), `#000000` explanation of O*NET Importance/Level mapping + TF-IDF cosine ranking, and `#000000` / `#0f1011` or primary action CTA (`Start Now →` / `View Roadmap →`).
- Accompanying 2-column grid of flat Graphite (`#2e2e2e`) cards (`16px` radius, `32px` padding) covering Career-Oriented Skill Assessment, Personalised Gap Analysis, TF-IDF Recommendations, Structured Roadmap, and Progress Tracking.

### Dark Gallery Footer (`footer` block in `home.html`)
- `#090a0b` Abyss background with `1px solid rgba(255,255,255,0.08)` top border, `brand_logo('light', 'md')`, `#9f9fa0` project summary, `Roboto Mono` uppercase section headings (`QUICK LINKS`, `ACCESS`), `#9f9fa0` → `#ffffff` links, and bottom attribution line.

## 6. Builder Handoff Notes

- Keep `style.css` untouched so `/careers`, `/student/*`, `/admin/*`, `/login`, and `/register` keep their current light styling.
- Ensure `landing.css` overrides Bootstrap defaults (`.btn`, `.card`, `.navbar`, `body`) only inside `body.cp-landing`.
- Verify responsive behavior at mobile (`375px`), tablet (`768px`), and desktop (`1280px+`) breakpoints—particularly the `80px` display headline clamping down cleanly on mobile and the `90px` showcase padding scaling down to `24px–32px` on small viewports.
