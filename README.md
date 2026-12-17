# Career-Based Learning Path and Skill Gap Recommendation System

## Run locally (Windows)
1. Install Python 3.10+.
2. Extract this ZIP and open Command Prompt in the project folder.
3. Run `py -m venv venv`
4. Run `venv\Scripts\activate`
5. Run `pip install -r requirements.txt`
6. (Optional, to refresh/import O*NET data) Run `python import_onet.py --dir data/onet`
7. Run `python app.py`
8. Open http://127.0.0.1:5000

## Admin login
Email: `admin@careerpath.local`  
Password: `Admin@123`

Students can register through the Register page.

## Included features
- Comprehensive O*NET 31.1 occupation directory (1,016 O*NET occupations + starter careers across 15 broad categories)
- Search by occupation title, O*NET-SOC code, keywords, skills, software tools, and 54,000+ alternate job titles without duplicate career records
- Paginated directory browsing and dedicated Career Details pages
- Student registration/login and admin login
- Career selection and current-skill selection
- Application-provided MCQ tests for selected skills
- Score calculation and estimated 0–5 proficiency level
- Met / Weak / Missing skill-gap analysis linked to O*NET occupation skills
- TF-IDF and cosine-similarity course ranking
- Course links and learning progress tracking
- Admin dashboard to add, edit, and manage careers, skill mappings, questions, courses, and students
- SQLite database auto-created on first run; CSV reference data imported automatically

## Dataset & O*NET 31.1 Integration Note
- The `data/` starter CSVs (`careers.csv`, `career_skills.csv`, `courses.csv`, `questions.csv`) are demonstration data; `data/onet/` holds the official **O*NET 31.1 Database** CSV tables (`occupation_data.csv`, `essential_skills.csv`, `transferable_skills.csv`, `job_titles.csv`, `sample_of_reported_titles.csv`, `software_skills.csv`).
- **O*NET Scale Mapping (Documented Project Interpretation):** O*NET does not provide a native 0–5 proficiency scale. O*NET provides **Importance (`IM`, 1.00–5.00)** and **Level (`LV`, 0.00–7.00)** ratings. `import_onet.py` stores the raw `importance` and `onet_level` values alongside each career-skill mapping (filtering `IM >= 2.0`, excluding suppressed/not-relevant entries) and derives the application's `1–5` `required` scale using `round(IM)` clamped to `1–5`. Residual/military O*NET codes without published skill ratings are stored without invented ratings.
- **Assessment note:** MCQ-based levels are estimates, not proof of practical expertise. If a required career skill was not selected by a student, the app marks it Missing for this analysis; this does not prove the student has no knowledge of it.
- **Recommendation method:** TF-IDF converts skill and course text into numerical vectors. Cosine similarity compares the vectors and ranks courses associated with weak/missing skills.

**Attribution:** O*NET 31.1 Database, U.S. Department of Labor, Employment and Training Administration (Creative Commons Attribution 4.0 International License: https://www.onetcenter.org/license_db.html).
