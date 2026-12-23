from datetime import timedelta
from functools import wraps
import math
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.security import check_password_hash, generate_password_hash

from career_advisor import chat_career_advisor, suggest_careers
from coding_challenges import CHALLENGES, get_coding_challenges_for_skill, is_coding_skill
from course_catalog_sync import ensure_courses_for_all_skills
from curated_careers import CURATED_CAREERS, sync_curated_careers
from db_compat import IntegrityError, get_connection
from email_verify import (
    generate_otp,
    is_otp_expired,
    is_verification_exempt,
    otp_expiry_iso,
    requires_login_otp,
    send_verification_email,
)
from import_onet import CATEGORIES, EDUCATION_LEVEL_ORDER, classify_category, ensure_schema

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
ARCHIVE_DB = ROOT / 'backups' / 'career_learning.db'
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'replace-this-secret-key-before-deployment')
app.permanent_session_lifetime = timedelta(days=14)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0


@app.url_defaults
def _add_static_cache_buster(endpoint, values):
    if endpoint == 'static' and 'filename' in values and 'v' not in values:
        static_path = ROOT / 'static' / values['filename']
        if static_path.is_file():
            values['v'] = int(static_path.stat().st_mtime)

SKILL_QUERY_HINTS = {
    'Programming': 'Programming Python JavaScript HTML CSS software development coding algorithms',
    'Programming Fundamentals': 'Programming Python JavaScript basics data structures algorithms',
    'Python or Java': 'Python basics intermediate programming object oriented',
    'Python or JavaScript': 'Python JavaScript programming basics DOM functions',
    'Selenium or Playwright': 'JavaScript Python web automation DOM HTML CSS selectors',
    'Selenium WebDriver': 'Java object oriented programming web automation HTML CSS',
    'Playwright': 'JavaScript TypeScript web automation async DOM',
    'Test Automation': 'Python JavaScript programming automation algorithms debugging',
    'API Testing': 'SQL Python JavaScript backend API JSON data',
    'RESTful APIs': 'Python JavaScript SQL backend web development',
    'REST & GraphQL APIs': 'JavaScript Python SQL backend web APIs',
    'SQL Basics': 'SQL queries SELECT WHERE filtering database',
    'Database Design': 'SQL database normalization queries joins',
    'Backend Frameworks': 'Python intermediate web backend SQL',
    'React or Angular': 'JavaScript HTML CSS frontend web development',
    'Responsive Design': 'CSS HTML responsive styling layouts box model',
    'Web Accessibility': 'HTML semantic CSS web structure',
    'Git': 'Git version control commits branches GitHub',
    'Complex Problem Solving': 'Complex Problem Solving algorithms logic debugging critical thinking',
    'Technology Design': 'Technology Design HTML CSS JavaScript Python web software design',
    'Mathematics': 'Mathematics Statistics mean median variance quantitative data analysis',
    'Systems Analysis': 'Systems Analysis SQL database data visualization analysis',
    'Systems Evaluation': 'Systems Evaluation data visualization statistics analysis',
    'Operations Analysis': 'Operations Analysis Excel spreadsheet business data analysis',
    'Quality Control Analysis': 'Quality Control Analysis Excel data cleaning testing debugging',
    'Active Learning': 'Active Learning beginner fundamentals course tutorial',
    'Critical Thinking': 'Critical Thinking problem solving logic data analysis',
}


def db():
    return get_connection()


def init():
    last_err = None
    for attempt in range(2):
        c = None
        try:
            c = db()
            ensure_schema(c)
            break
        except Exception as exc:
            last_err = exc
            if c is not None:
                try:
                    c._conn.close()
                except Exception:
                    pass
            if attempt == 1:
                raise
    else:
        raise last_err
    if c.execute('SELECT COUNT(*) FROM careers').fetchone()[0] == 0:
        for r in pd.read_csv(ROOT / 'data/careers.csv').fillna('').itertuples(index=False):
            cat = classify_category('', r.career_name)
            c.execute(
                'INSERT INTO careers(id, name, description, onet_code, category, source, is_active) VALUES(?,?,?,?,?,?,1)',
                (int(r.career_id), r.career_name, r.description, None, cat, 'starter'),
            )

    def sid(n):
        c.execute('INSERT OR IGNORE INTO skills(name) VALUES(?)', (n,))
        return c.execute('SELECT id FROM skills WHERE name=?', (n,)).fetchone()[0]

    if c.execute('SELECT COUNT(*) FROM career_skills').fetchone()[0] == 0:
        for r in pd.read_csv(ROOT / 'data/career_skills.csv').itertuples(index=False):
            c.execute(
                'INSERT INTO career_skills(career_id,skill_id,required,priority,source) VALUES(?,?,?,?,?)',
                (int(r.career_id), sid(r.skill_name), int(r.required_level), r.priority, 'starter'),
            )
    if c.execute('SELECT COUNT(*) FROM questions').fetchone()[0] == 0:
        for r in pd.read_csv(ROOT / 'data/questions.csv').fillna('').itertuples(index=False):
            c.execute('INSERT INTO questions(skill_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)', (sid(r.skill), r.question, r.a, r.b, r.c, r.d, r.answer))
    if c.execute('SELECT COUNT(*) FROM courses').fetchone()[0] == 0:
        for r in pd.read_csv(ROOT / 'data/courses.csv').fillna('').itertuples(index=False):
            c.execute(
                'INSERT INTO courses(id,title,description,platform,skill_id,level,url) VALUES(?,?,?,?,?,?,?)',
                (int(r.course_id), r.title, r.description, r.platform, sid(r.skill), r.level, r.url),
            )
    if not c.execute("SELECT id FROM users WHERE email='admin@careerpath.local'").fetchone():
        c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)', ('Administrator', 'admin@careerpath.local', generate_password_hash('Admin@123'), 'admin'))
    if c.execute("SELECT COUNT(*) FROM careers WHERE source='curated'").fetchone()[0] < len(CURATED_CAREERS):
        sync_curated_careers(c)
    ensure_courses_for_all_skills(c)
    c.commit()
    c.close()


def logged(fn):
    @wraps(fn)
    def w(*a, **k):
        if not session.get('uid'):
            flash('Please log in first.', 'warning')
            target = 'admin_login' if request.path.startswith('/admin') else 'student_login'
            return redirect(url_for(target))
        return fn(*a, **k)
    return w


def role(r):
    def deco(fn):
        @wraps(fn)
        def w(*a, **k):
            if session.get('role') != r:
                flash('Not authorised.', 'danger')
                return redirect(url_for('home'))
            return fn(*a, **k)
        return w
    return deco


def level(score):
    return 0 if score < 20 else 1 if score < 40 else 2 if score < 60 else 3 if score < 75 else 4 if score < 90 else 5


def careers_for(c, u):
    rows = c.execute(
        '''
        SELECT ca.*, sc.id AS selection_id
        FROM student_career sc
        JOIN careers ca ON ca.id = sc.career_id
        WHERE sc.user_id = ? AND COALESCE(ca.is_active, 1) = 1
        ORDER BY sc.id DESC
        ''',
        (u,),
    ).fetchall()
    seen = set()
    unique_rows = []
    for r in rows:
        if r['id'] not in seen:
            seen.add(r['id'])
            unique_rows.append(r)
    return unique_rows


def career_for(c, u, requested_cid=None):
    selected = careers_for(c, u)
    by_id = {ca['id']: ca for ca in selected}
    if requested_cid and requested_cid in by_id:
        return by_id[requested_cid]
    active_cid = session.get('active_career_id')
    if active_cid and active_cid in by_id:
        return by_id[active_cid]
    return selected[0] if selected else None


def add_student_career(c, u, cid):
    existing = c.execute(
        'SELECT id FROM student_career WHERE user_id=? AND career_id=?',
        (u, cid),
    ).fetchone()
    if not existing:
        c.execute('INSERT INTO student_career(user_id, career_id) VALUES(?,?)', (u, cid))
    session['active_career_id'] = cid


def latest(c, u, s):
    return c.execute('SELECT * FROM results WHERE user_id=? AND skill_id=? ORDER BY id DESC LIMIT 1', (u, s)).fetchone()


def _workspace_skill_rows(c, user_id, career_id):
    """Return skills selected specifically for a student's career workspace."""
    if not career_id:
        return []
    return c.execute(
        '''
        SELECT s.id, s.name
        FROM student_career_skills scs
        JOIN skills s ON s.id = scs.skill_id
        WHERE scs.user_id = ? AND scs.career_id = ?
        ORDER BY s.name
        ''',
        (user_id, career_id),
    ).fetchall()


_COURSE_LEVEL_PROFICIENCY = {
    'beginner': 3,
    'basic': 3,
    'intro': 3,
    'fundamental': 3,
    'intermediate': 4,
    'advanced': 5,
}


def _completed_course_levels_by_skill(c, user_id):
    """Return effective 1-5 proficiency earned per skill_id from Completed courses."""
    levels = {}
    for row in c.execute(
        '''
        SELECT co.skill_id, co.level
        FROM progress p
        JOIN courses co ON co.id = p.course_id
        WHERE p.user_id = ? AND p.status = 'Completed'
        ''',
        (user_id,),
    ).fetchall():
        tier = _COURSE_LEVEL_PROFICIENCY.get((row['level'] or '').strip().lower(), 3)
        prev = levels.get(row['skill_id'], 0)
        levels[row['skill_id']] = min(5, max(prev, tier) + 1) if prev else tier
    return levels


def _assessments_complete_for_career(c, user_id, career_id):
    """Return True when the student has no selected skills yet, or all selected skills are assessed."""
    ws_sk = _workspace_skill_rows(c, user_id, career_id)
    if not ws_sk:
        return True
    assessed_ids = {
        r['skill_id']
        for r in c.execute('SELECT DISTINCT skill_id FROM results WHERE user_id=?', (user_id,)).fetchall()
    }
    return all(s['id'] in assessed_ids for s in ws_sk)


def compute_skill_gaps(c, user_id, career_id):
    """Build skill gap rows and summary status counts for a student and target career."""
    req = c.execute(
        '''
        SELECT s.id, s.name, cs.required, cs.priority, cs.importance, cs.onet_level, cs.source
        FROM career_skills cs
        JOIN skills s ON s.id=cs.skill_id
        WHERE cs.career_id=?
        ORDER BY CASE WHEN cs.source IN ('curated', 'domain_mapped', 'starter') THEN 0 ELSE 1 END,
                 CASE cs.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 COALESCE(cs.importance, cs.required) DESC,
                 s.name
        ''',
        (career_id,),
    ).fetchall()
    selected_ids = {r['id'] for r in _workspace_skill_rows(c, user_id, career_id)}
    latest_by_skill = {
        r['skill_id']: r
        for r in c.execute(
            'SELECT DISTINCT ON (skill_id) * FROM results WHERE user_id=? ORDER BY skill_id, id DESC',
            (user_id,),
        ).fetchall()
    }
    completed_by_skill = _completed_course_levels_by_skill(c, user_id)
    rows = []
    counts = {'met': 0, 'weak': 0, 'missing': 0, 'pending': 0}
    for x in req:
        selected = x['id'] in selected_ids
        r = latest_by_skill.get(x['id'])
        course_lv = completed_by_skill.get(x['id'], 0)
        if course_lv > 0:
            ass = max(r['level'] if r else 0, course_lv)
            gap = max(0, x['required'] - ass)
            status = 'Met' if gap == 0 else 'Weak'
            counts['met' if gap == 0 else 'weak'] += 1
        elif not selected:
            ass, gap, status = 0, x['required'], 'Missing'
            counts['missing'] += 1
        elif not r:
            ass, gap, status = None, None, 'Not Assessed'
            counts['pending'] += 1
        else:
            ass = r['level']
            gap = max(0, x['required'] - ass)
            status = 'Met' if gap == 0 else 'Weak'
            counts['met' if gap == 0 else 'weak'] += 1
        rows.append(
            dict(
                id=x['id'],
                name=x['name'],
                required=x['required'],
                assessed=ass,
                gap=gap,
                status=status,
                priority=x['priority'],
                importance=x['importance'],
                onet_level=x['onet_level'],
                source=x['source'],
            )
        )
    return rows, counts


def query_careers(c, q='', category='', skill='', education='', page=1, per_page=20, include_inactive=False):
    """Search, filter, and paginate individual careers cleanly across all records."""
    where_clauses = []
    params = []
    q_clean = (q or '').strip()
    cat_clean = (category or '').strip()
    skill_clean = (skill or '').strip()
    edu_clean = (education or '').strip()

    if not include_inactive:
        where_clauses.append('COALESCE(ca.is_active, 1) = 1')

    if cat_clean and cat_clean != 'All':
        where_clauses.append('ca.category = ?')
        params.append(cat_clean)

    if skill_clean:
        where_clauses.append('''
            EXISTS (
                SELECT 1 FROM career_skills cs
                JOIN skills s ON s.id = cs.skill_id
                WHERE cs.career_id = ca.id AND lower(s.name) = lower(?)
            )
        ''')
        params.append(skill_clean)

    if edu_clean:
        where_clauses.append('ca.education_level = ?')
        params.append(edu_clean)

    if q_clean:
        like = f'%{q_clean}%'
        where_clauses.append('''(
            ca.name LIKE ?
            OR COALESCE(ca.onet_code, '') LIKE ?
            OR COALESCE(ca.description, '') LIKE ?
            OR EXISTS (
                SELECT 1 FROM career_alternate_titles at
                WHERE at.career_id = ca.id AND (at.title LIKE ? OR at.short_title LIKE ?)
            )
            OR EXISTS (
                SELECT 1 FROM career_skills cs
                JOIN skills s ON s.id = cs.skill_id
                WHERE cs.career_id = ca.id AND s.name LIKE ?
            )
            OR EXISTS (
                SELECT 1 FROM career_software_skills sw
                WHERE sw.career_id = ca.id AND (sw.example LIKE ? OR sw.category LIKE ?)
            )
        )''')
        params.extend([like, like, like, like, like, like, like, like])

    where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''
    total = c.execute(f'SELECT COUNT(*) FROM careers ca {where_sql}', params).fetchone()[0]

    per_page = max(10, min(60, per_page))
    total_pages = max(1, math.ceil(total / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    if q_clean:
        like = f'%{q_clean}%'
        order_sql = '''
            ORDER BY
                CASE WHEN lower(ca.name) = lower(?) THEN 0
                     WHEN ca.name LIKE ? THEN 1
                     WHEN COALESCE(ca.onet_code, '') LIKE ? THEN 2
                     WHEN EXISTS (SELECT 1 FROM career_alternate_titles at WHERE at.career_id=ca.id AND lower(at.title)=lower(?)) THEN 3
                     WHEN EXISTS (SELECT 1 FROM career_alternate_titles at WHERE at.career_id=ca.id AND at.title LIKE ?) THEN 4
                     WHEN EXISTS (SELECT 1 FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=ca.id AND s.name LIKE ?) THEN 5
                     ELSE 6 END,
                ca.name ASC
        '''
        order_params = [q_clean, like, like, q_clean, like, like]
    else:
        order_sql = "ORDER BY CASE WHEN ca.source IN ('starter', 'curated') THEN 0 ELSE 1 END, ca.name ASC"
        order_params = []

    rows = c.execute(
        f'''
        SELECT ca.*,
               (SELECT COUNT(*) FROM career_skills cs WHERE cs.career_id = ca.id) AS skill_cnt,
               (SELECT COUNT(*) FROM career_alternate_titles at WHERE at.career_id = ca.id) AS alt_cnt
        FROM careers ca
        {where_sql}
        {order_sql}
        LIMIT ? OFFSET ?
        ''',
        params + order_params + [per_page, offset],
    ).fetchall()

    career_ids = [r['id'] for r in rows]
    skills_map = {}
    if career_ids:
        placeholders = ','.join('?' for _ in career_ids)
        for sr in c.execute(
            f'''
            SELECT cs.career_id, s.name, cs.required, cs.priority, cs.importance
            FROM career_skills cs
            JOIN skills s ON s.id = cs.skill_id
            WHERE cs.career_id IN ({placeholders})
            ORDER BY CASE cs.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                     COALESCE(cs.importance, cs.required) DESC,
                     s.name
            ''',
            career_ids,
        ).fetchall():
            skills_map.setdefault(sr['career_id'], []).append(sr)

    return {
        'rows': rows,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
        'skills_map': skills_map,
    }


def category_summary(c):
    """Return all 15 categories with real active database career counts."""
    raw_counts = {
        r['category']: r['cnt']
        for r in c.execute('SELECT category, COUNT(*) AS cnt FROM careers WHERE COALESCE(is_active, 1)=1 GROUP BY category').fetchall()
    }
    return [(cat, raw_counts.get(cat, 0)) for cat in CATEGORIES]


def recommend_courses_for_skills(c, skill_names, career_title='', limit=6):
    """Return relevant courses via direct skill match and TF-IDF similarity fallback."""
    if not skill_names and not career_title:
        return []
    placeholders = ','.join('?' for _ in skill_names) if skill_names else ''
    direct = []
    seen_ids = set()
    if skill_names:
        direct = c.execute(
            f'''
            SELECT co.*, s.name AS skill
            FROM courses co
            JOIN skills s ON s.id = co.skill_id
            WHERE s.name IN ({placeholders})
            ORDER BY co.id
            ''',
            list(skill_names),
        ).fetchall()
    results = []
    for co in direct:
        seen_ids.add(co['id'])
        results.append(dict(id=co['id'], title=co['title'], description=co['description'], platform=co['platform'], level=co['level'], url=co['url'], skill=co['skill'], score=1.0))

    if len(results) < limit:
        all_courses = c.execute('SELECT co.*, s.name AS skill FROM courses co JOIN skills s ON s.id=co.skill_id').fetchall()
        remaining = [co for co in all_courses if co['id'] not in seen_ids]
        if remaining:
            hints = ' '.join(SKILL_QUERY_HINTS.get(sn, sn) for sn in skill_names)
            query = f'{career_title} {hints}'.strip()
            docs = [query] + [f"{z['title']} {z['description']} {z['skill']} {z['level']}" for z in remaining]
            mat = TfidfVectorizer(stop_words='english').fit_transform(docs)
            scores = cosine_similarity(mat[0:1], mat[1:]).flatten()
            for score, co in sorted(zip(scores, remaining), key=lambda z: z[0], reverse=True):
                if float(score) < 0.06:
                    continue
                results.append(dict(id=co['id'], title=co['title'], description=co['description'], platform=co['platform'], level=co['level'], url=co['url'], skill=co['skill'], score=round(float(score), 3)))
                if len(results) >= limit:
                    break
    return results[:limit]


@app.route('/')
def home():
    if session.get('uid'):
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dash'))
    c = db()
    total_careers = c.execute('SELECT COUNT(*) FROM careers WHERE COALESCE(is_active, 1)=1').fetchone()[0]
    total_alt_titles = c.execute('SELECT COUNT(*) FROM career_alternate_titles').fetchone()[0]
    cat_counts = category_summary(c)
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    courses = c.execute(
        'SELECT co.*, s.name AS skill FROM courses co JOIN skills s ON s.id=co.skill_id ORDER BY co.id LIMIT 12'
    ).fetchall()
    sample_careers = query_careers(c, page=1, per_page=12)
    c.close()

    skill_freq = {}
    for co in courses:
        skill_freq[co['skill']] = skill_freq.get(co['skill'], 0) + 1
    resource_skills = [
        name for name, _cnt in sorted(skill_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:7]
    ]
    return render_template(
        'home.html',
        total_careers=total_careers,
        total_alt_titles=total_alt_titles,
        total_skills=len(skills),
        cat_counts=cat_counts,
        sample_careers=sample_careers,
        skills=skills,
        courses=courses,
        resource_skills=resource_skills,
    )


_CATALOG_META_CACHE = {'ts': 0.0, 'data': None}
_CATALOG_META_TTL = 300.0


def _get_catalog_meta(c):
    import time as _time
    now = _time.monotonic()
    cached = _CATALOG_META_CACHE['data']
    if cached is not None and (now - _CATALOG_META_CACHE['ts']) < _CATALOG_META_TTL:
        return cached
    cat_counts = category_summary(c)
    total_all = c.execute('SELECT COUNT(*) FROM careers WHERE COALESCE(is_active, 1)=1').fetchone()[0]
    filter_skills = [
        r['name']
        for r in c.execute(
            '''
            SELECT DISTINCT s.name
            FROM skills s
            JOIN career_skills cs ON cs.skill_id = s.id
            JOIN careers ca ON ca.id = cs.career_id
            WHERE COALESCE(ca.is_active, 1) = 1
            ORDER BY s.name
            '''
        ).fetchall()
    ]
    present_edu = {
        r['education_level']
        for r in c.execute("SELECT DISTINCT education_level FROM careers WHERE COALESCE(is_active, 1)=1 AND COALESCE(education_level, '') != ''").fetchall()
    }
    education_options = [e for e in EDUCATION_LEVEL_ORDER if e in present_edu]
    meta = (cat_counts, total_all, filter_skills, education_options)
    _CATALOG_META_CACHE['data'] = meta
    _CATALOG_META_CACHE['ts'] = now
    return meta


@app.route('/careers')
def careers_directory():
    c = db()
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    skill = request.args.get('skill', '').strip()
    education = request.args.get('education', '').strip()
    page = request.args.get('page', 1, type=int) or 1
    per_page = request.args.get('per_page', 20, type=int) or 20

    result = query_careers(c, q=q, category=category, skill=skill, education=education, page=page, per_page=per_page)
    cat_counts, total_all, filter_skills, education_options = _get_catalog_meta(c)

    current_career = None
    selected_careers = []
    selected_career_ids = set()
    student_skill_names = []
    if session.get('uid') and session.get('role') == 'student':
        selected_careers = careers_for(c, session['uid'])
        selected_career_ids = {ca['id'] for ca in selected_careers}
        current_career = career_for(c, session['uid'])
        student_skill_names = [
            r['name']
            for r in c.execute(
                'SELECT DISTINCT s.name FROM student_career_skills scs JOIN skills s ON s.id = scs.skill_id WHERE scs.user_id=? ORDER BY s.name',
                (session['uid'],),
            ).fetchall()
        ]

    c.close()
    return render_template(
        'careers/directory.html',
        q=q,
        category=category,
        skill=skill,
        education=education,
        cat_counts=cat_counts,
        filter_skills=filter_skills,
        education_options=education_options,
        total_all=total_all,
        current_career=current_career,
        selected_careers=selected_careers,
        selected_career_ids=selected_career_ids,
        student_skill_names=student_skill_names,
        **result,
    )


@app.route('/api/career-suggestions', methods=['POST'])
def api_career_suggestions():
    payload = request.get_json(silent=True) or {}
    skills_text = str(payload.get('skills') or request.form.get('skills') or '').strip()
    if not skills_text:
        return jsonify({'error': 'Please enter at least one skill.', 'suggestions': []}), 400
    c = db()
    selected_ids = set()
    if session.get('uid') and session.get('role') == 'student':
        selected_ids = {ca['id'] for ca in careers_for(c, session['uid'])}
    data = suggest_careers(c, skills_text, skill_hints=SKILL_QUERY_HINTS, top_k=6)
    c.close()
    for item in data['suggestions']:
        item['is_selected'] = item['id'] in selected_ids
        item['detail_url'] = url_for('career_detail', cid=item['id'])
        item['select_url'] = url_for('select_career', cid=item['id'])
        item['workspace_url'] = url_for('career_workspace', cid=item['id'])
    return jsonify(data)


@app.route('/ai-advisor')
def ai_advisor():
    c = db()
    selected_careers = []
    student_skill_names = []
    if session.get('uid') and session.get('role') == 'student':
        selected_careers = careers_for(c, session['uid'])
        student_skill_names = [
            r['name']
            for r in c.execute(
                'SELECT DISTINCT s.name FROM student_career_skills scs JOIN skills s ON s.id = scs.skill_id WHERE scs.user_id=? ORDER BY s.name',
                (session['uid'],),
            ).fetchall()
        ]
    c.close()
    return render_template(
        'careers/ai_advisor.html',
        selected_careers=selected_careers,
        student_skill_names=student_skill_names,
    )


@app.route('/api/career-chat', methods=['POST'])
def api_career_chat():
    payload = request.get_json(silent=True) or {}
    messages = payload.get('messages')
    if not isinstance(messages, list) or not messages:
        return jsonify({'error': 'Please send a message to start chatting.'}), 400
    c = db()
    selected_ids = set()
    if session.get('uid') and session.get('role') == 'student':
        selected_ids = {ca['id'] for ca in careers_for(c, session['uid'])}
    data = chat_career_advisor(c, messages, skill_hints=SKILL_QUERY_HINTS, top_k=4)
    c.close()
    for item in data['suggestions']:
        item['is_selected'] = item['id'] in selected_ids
        item['detail_url'] = url_for('career_detail', cid=item['id'])
        item['select_url'] = url_for('select_career', cid=item['id'])
        item['workspace_url'] = url_for('career_workspace', cid=item['id'])
    return jsonify(data)


@app.route('/careers/<int:cid>')
def career_detail(cid):
    c = db()
    is_admin = session.get('role') == 'admin'
    career = c.execute('SELECT * FROM careers WHERE id=?', (cid,)).fetchone()
    if not career or (not is_admin and not career['is_active']):
        c.close()
        flash('Career not found.', 'warning')
        return redirect(url_for('careers_directory'))

    skills = c.execute(
        '''
        SELECT s.id, s.name, cs.required, cs.priority, cs.importance, cs.onet_level, cs.source,
               (SELECT COUNT(*) FROM questions q WHERE q.skill_id = s.id) AS question_cnt
        FROM career_skills cs
        JOIN skills s ON s.id = cs.skill_id
        WHERE cs.career_id = ?
        ORDER BY CASE cs.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 COALESCE(cs.importance, cs.required) DESC,
                 s.name
        ''',
        (cid,),
    ).fetchall()

    alt_titles = c.execute(
        '''
        SELECT title, short_title, source
        FROM career_alternate_titles
        WHERE career_id = ?
        ORDER BY CASE WHEN source='curated' THEN 0 WHEN source='onet_reported_titles' THEN 1 ELSE 2 END, title
        ''',
        (cid,),
    ).fetchall()

    software_skills = c.execute(
        '''
        SELECT example, category, hot_technology, in_demand
        FROM career_software_skills
        WHERE career_id = ?
        ORDER BY CASE WHEN hot_technology='Y' THEN 0 ELSE 1 END,
                 CASE WHEN in_demand='Y' THEN 0 ELSE 1 END,
                 example
        ''',
        (cid,),
    ).fetchall()

    responsibilities = [line.strip() for line in (career['responsibilities'] or '').splitlines() if line.strip()]
    related_courses = recommend_courses_for_skills(c, [s['name'] for s in skills], career_title=career['name'], limit=6)

    is_current = False
    is_selected = False
    selected_skill_ids = set()
    if session.get('uid') and session.get('role') == 'student':
        selected_careers = careers_for(c, session['uid'])
        selected_career_ids = {ca['id'] for ca in selected_careers}
        is_selected = cid in selected_career_ids
        cur = career_for(c, session['uid'])
        is_current = bool(cur and cur['id'] == cid)
        selected_skill_ids = {
            r['skill_id'] for r in c.execute('SELECT skill_id FROM student_skills WHERE user_id=?', (session['uid'],)).fetchall()
        }

    c.close()
    return render_template(
        'careers/detail.html',
        career=career,
        responsibilities=responsibilities,
        skills=skills,
        alt_titles=alt_titles,
        software_skills=software_skills,
        related_courses=related_courses,
        is_current=is_current,
        is_selected=is_selected,
        selected_skill_ids=selected_skill_ids,
    )


@app.route('/careers/<int:cid>/select', methods=['GET', 'POST'])
@logged
@role('student')
def select_career(cid):
    c = db()
    career = c.execute('SELECT * FROM careers WHERE id=? AND COALESCE(is_active, 1)=1', (cid,)).fetchone()
    if not career:
        c.close()
        flash('Career not found or inactive.', 'warning')
        return redirect(url_for('careers_directory'))

    u = session['uid']
    add_student_career(c, u, cid)
    session['active_career_id'] = cid
    c.commit()
    c.close()

    next_target = request.values.get('next', '').strip()
    if next_target == 'careers':
        flash(f'Added {career["name"]} to your selected careers.', 'success')
        return redirect(
            url_for(
                'careers_directory',
                q=request.values.get('q', ''),
                category=request.values.get('category', ''),
                skill=request.values.get('skill', ''),
                education=request.values.get('education', ''),
                page=request.values.get('page', 1),
            )
        )

    flash(f'Added target career: {career["name"]}. Choose your current skills to continue.', 'success')
    return redirect(url_for('setup', career=cid))


@app.route('/student/career/<int:cid>/remove', methods=['POST'])
@logged
@role('student')
def remove_student_career(cid):
    c = db()
    u = session['uid']
    career = c.execute('SELECT name FROM careers WHERE id=?', (cid,)).fetchone()
    c.execute('DELETE FROM student_career WHERE user_id=? AND career_id=?', (u, cid))
    c.commit()
    remaining = careers_for(c, u)
    c.close()

    if session.get('active_career_id') == cid:
        if remaining:
            session['active_career_id'] = remaining[0]['id']
        else:
            session.pop('active_career_id', None)

    label = career['name'] if career else 'Career'
    flash(f'Removed {label} from your selected careers.', 'info')

    if request.values.get('next', '').strip() == 'careers':
        return redirect(
            url_for(
                'careers_directory',
                q=request.values.get('q', ''),
                category=request.values.get('category', ''),
                skill=request.values.get('skill', ''),
                education=request.values.get('education', ''),
                page=request.values.get('page', 1),
            )
        )
    return redirect(url_for('dash'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('uid'):
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dash'))
    form_name = ''
    form_email = ''
    if request.method == 'POST':
        n = request.form.get('name', '').strip()
        e = request.form.get('email', '').strip().lower()
        p = request.form.get('password', '')
        cp = request.form.get('confirm_password')
        form_name, form_email = n, e
        if not n or len(p) < 6:
            flash('Enter your name and a password of at least 6 characters.', 'danger')
        elif cp is not None and p != cp:
            flash('Passwords do not match.', 'danger')
        else:
            c = db()
            try:
                if is_verification_exempt(e, 'student'):
                    c.execute(
                        'INSERT INTO users(name,email,password,role,is_verified,require_login_otp) VALUES(?,?,?,?,?,?)',
                        (n, e, generate_password_hash(p), 'student', 1, 0),
                    )
                    c.commit()
                    flash('Account created. Please log in.', 'success')
                    return redirect(url_for('student_login'))

                code = generate_otp()
                exp = otp_expiry_iso(10)
                c.execute(
                    'INSERT INTO users(name,email,password,role,is_verified,verify_code,verify_expires,require_login_otp) VALUES(?,?,?,?,?,?,?,?)',
                    (n, e, generate_password_hash(p), 'student', 0, code, exp, 1),
                )
                c.commit()
                sent, status_msg = send_verification_email(e, n, code)
                session['pending_verify_email'] = e
                session['pending_verify_mode'] = 'register'
                if sent:
                    flash(f'We sent a 6-digit verification code to {e}.', 'success')
                elif status_msg == 'not_configured':
                    print(f'[CareerPath] Demo verification code for {e}: {code}')
                    flash(f'Email sender is not configured yet. Demo verification code: {code}', 'info')
                else:
                    print(f'[CareerPath] Email send error for {e}: {status_msg}')
                    flash('Account created, but we could not send the email right now. Click Resend Code below.', 'warning')
                return redirect(url_for('verify_email'))
            except IntegrityError:
                try:
                    c.rollback()
                except Exception:
                    pass
                flash('Email already registered.', 'warning')
            finally:
                c.close()
    return render_template('register.html', form_name=form_name, form_email=form_email)


@app.route('/verify-email', methods=['GET', 'POST'])
def verify_email():
    if session.get('uid'):
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dash'))
    email = (request.form.get('email') or session.get('pending_verify_email') or '').strip().lower()
    mode = session.get('pending_verify_mode') or 'register'
    if request.method == 'POST':
        code = ''.join(ch for ch in request.form.get('code', '') if ch.isdigit())
        if not email:
            flash('Enter your registered email address and verification code.', 'danger')
            return render_template('verify_email.html', email=email, mode=mode)
        c = db()
        u = c.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if not u:
            c.close()
            flash('No account found for that email address.', 'danger')
            return render_template('verify_email.html', email=email, mode=mode)
        stored_code = (u['verify_code'] or '').strip()
        if not stored_code and u['is_verified'] != 0:
            c.close()
            session.pop('pending_verify_email', None)
            session.pop('pending_verify_mode', None)
            flash('Your email is already verified. Please sign in.', 'info')
            return redirect(url_for('student_login'))
        if not code or code != stored_code:
            c.close()
            flash('Invalid verification code. Please check and try again.', 'danger')
            return render_template('verify_email.html', email=email, mode=mode)
        if is_otp_expired(u['verify_expires']):
            c.close()
            flash('That verification code has expired. Click Resend Code to get a new one.', 'warning')
            return render_template('verify_email.html', email=email, mode=mode)
        c.execute(
            "UPDATE users SET is_verified=1, verify_code='', verify_expires='' WHERE id=?",
            (u['id'],),
        )
        c.commit()
        c.close()
        remember = bool(session.pop('pending_verify_remember', False))
        session.pop('pending_verify_email', None)
        session.pop('pending_verify_mode', None)
        if mode == 'login':
            session.clear()
            session.permanent = remember
            session['uid'] = u['id']
            session['role'] = u['role']
            session['name'] = u['name']
            return redirect(url_for('admin' if u['role'] == 'admin' else 'dash'))
        flash('Email verified! You can now sign in.', 'success')
        return redirect(url_for('student_login'))
    return render_template('verify_email.html', email=email, mode=mode)


@app.route('/resend-verification', methods=['POST'])
def resend_verification():
    email = (request.form.get('email') or session.get('pending_verify_email') or '').strip().lower()
    if not email:
        flash('Enter your email address to resend the verification code.', 'danger')
        return redirect(url_for('verify_email'))
    c = db()
    u = c.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
    if not u:
        c.close()
        flash('No account found for that email address.', 'danger')
        return redirect(url_for('verify_email'))
    if u['is_verified'] != 0 and not (u['verify_code'] or '').strip() and session.get('pending_verify_mode') != 'login':
        c.close()
        flash('Your email is already verified. Please sign in.', 'info')
        return redirect(url_for('student_login'))
    code = generate_otp()
    exp = otp_expiry_iso(10)
    c.execute('UPDATE users SET verify_code=?, verify_expires=? WHERE id=?', (code, exp, u['id']))
    c.commit()
    c.close()
    session['pending_verify_email'] = email
    sent, status_msg = send_verification_email(email, u['name'], code)
    if sent:
        flash(f'A new verification code was sent to {email}.', 'success')
    elif status_msg == 'not_configured':
        print(f'[CareerPath] Demo verification code for {email}: {code}')
        flash(f'Email sender is not configured yet. Demo verification code: {code}', 'info')
    else:
        print(f'[CareerPath] Email resend error for {email}: {status_msg}')
        flash('Could not send verification email right now. Please check SMTP settings in .env.', 'warning')
    return redirect(url_for('verify_email'))


def _handle_login(expected_role):
    """Shared authentication handler validating credentials and expected portal role."""
    if session.get('uid'):
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dash'))
    if request.method == 'POST':
        c = db()
        u = c.execute('SELECT * FROM users WHERE email=?', (request.form.get('email', '').strip().lower(),)).fetchone()
        if u and check_password_hash(u['password'], request.form.get('password', '')):
            if expected_role and u['role'] != expected_role:
                c.close()
                if expected_role == 'admin':
                    flash('Access denied. Please use Student Login for student accounts.', 'danger')
                else:
                    flash('Administrator accounts must sign in through Admin Login.', 'warning')
                return render_template('login.html', portal=expected_role)
            if requires_login_otp(u):
                code = generate_otp()
                exp = otp_expiry_iso(10)
                c.execute('UPDATE users SET verify_code=?, verify_expires=? WHERE id=?', (code, exp, u['id']))
                c.commit()
                c.close()
                sent, status_msg = send_verification_email(u['email'], u['name'], code)
                session['pending_verify_email'] = u['email']
                session['pending_verify_mode'] = 'login'
                session['pending_verify_remember'] = bool(request.form.get('remember'))
                if sent:
                    flash(f'We sent a 6-digit login verification code to {u["email"]}.', 'info')
                elif status_msg == 'not_configured':
                    print(f'[CareerPath] Demo login code for {u["email"]}: {code}')
                    flash(f'Email sender is not configured yet. Demo login code: {code}', 'info')
                else:
                    print(f'[CareerPath] Login email send error for {u["email"]}: {status_msg}')
                    flash('Could not send login verification email right now. Click Resend Code below.', 'warning')
                return redirect(url_for('verify_email'))
            c.close()
            session.clear()
            session.permanent = bool(request.form.get('remember'))
            session['uid'] = u['id']
            session['role'] = u['role']
            session['name'] = u['name']
            return redirect(url_for('admin' if u['role'] == 'admin' else 'dash'))
        c.close()
        flash('Invalid email or password.', 'danger')
    return render_template('login.html', portal=expected_role)


@app.route('/student-login', methods=['GET', 'POST'])
def student_login():
    return _handle_login('student')


@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    return _handle_login('admin')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        return _handle_login('student')
    return redirect(url_for('student_login'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


def _career_workspace_context(c, u, ca, all_sk=None, all_rs=None, all_tracked=None):
    """Build per-career metrics, gap analysis, assessment status, and course lists."""
    sk = _workspace_skill_rows(c, u, ca['id']) if ca else []
    rs_all = all_rs if all_rs is not None else c.execute(
        'SELECT s.id,s.name,r.score,r.level FROM results r JOIN skills s ON s.id=r.skill_id WHERE r.user_id=? AND r.id IN (SELECT MAX(id) FROM results WHERE user_id=? GROUP BY skill_id) ORDER BY s.name',
        (u, u),
    ).fetchall()

    gap_rows, gap_counts = ([], {'met': 0, 'weak': 0, 'missing': 0, 'pending': 0})
    if ca:
        gap_rows, gap_counts = compute_skill_gaps(c, u, ca['id'])

    req_count = len(gap_rows)
    if req_count:
        readiness_pct = round(
            sum(
                min(g['assessed'] if g['assessed'] is not None else 0, max(g['required'] or 1, 1))
                / max(g['required'] or 1, 1)
                for g in gap_rows
            )
            / req_count
            * 100
        )
    else:
        readiness_pct = 0

    req_skill_ids = {g['id'] for g in gap_rows}
    req_skill_names = {g['name'] for g in gap_rows}
    workspace_skill_ids = req_skill_ids | {s['id'] for s in sk}
    rs = [r for r in rs_all if r['id'] in workspace_skill_ids]
    assessed_ids = {r['id'] for r in rs}
    pending_skills = [s for s in sk if s['id'] not in assessed_ids]

    all_tracked_rows = all_tracked if all_tracked is not None else c.execute(
        'SELECT co.id,co.title,co.platform,co.level,s.name AS skill,p.status FROM progress p JOIN courses co ON co.id=p.course_id JOIN skills s ON s.id=co.skill_id WHERE p.user_id=? ORDER BY p.updated DESC',
        (u,),
    ).fetchall()

    career_tracked = [t for t in all_tracked_rows if t['skill'] in req_skill_names] if req_skill_names else []
    tracked_courses = career_tracked if career_tracked else (all_tracked_rows if not ca else [])
    progress_summary = {
        'total': len(tracked_courses),
        'completed': sum(1 for t in tracked_courses if t['status'] == 'Completed'),
        'in_progress': sum(1 for t in tracked_courses if t['status'] == 'In Progress'),
    }

    preview_courses = []
    if not tracked_courses and gap_rows:
        gap_skill_names = [g['name'] for g in gap_rows if g['status'] in ('Weak', 'Missing')]
        if gap_skill_names:
            preview_courses = recommend_courses_for_skills(
                c, gap_skill_names, career_title=ca['name'] if ca else '', limit=4
            )

    # Order current skills and assessments with this career's required skills first
    sk_ordered = sorted(sk, key=lambda s: (0 if s['id'] in req_skill_ids else 1, s['name']))
    rs_ordered = sorted(rs, key=lambda r: (0 if r['id'] in req_skill_ids else 1, r['name']))
    pending_ordered = sorted(pending_skills, key=lambda s: (0 if s['id'] in req_skill_ids else 1, s['name']))
    assessments_complete = len(pending_ordered) == 0
    if not assessments_complete:
        tracked_courses = []
        preview_courses = []
        progress_summary = {'total': 0, 'completed': 0, 'in_progress': 0}

    return {
        'sk': sk_ordered,
        'rs': rs_ordered,
        'pending_skills': pending_ordered,
        'assessments_complete': assessments_complete,
        'req_skill_ids': req_skill_ids,
        'req_count': req_count,
        'gap_rows': gap_rows,
        'gap_counts': gap_counts,
        'readiness_pct': readiness_pct,
        'tracked_courses': tracked_courses,
        'preview_courses': preview_courses,
        'progress_summary': progress_summary,
    }


@app.route('/student')
@logged
@role('student')
def dash():
    c = db()
    u = session['uid']
    selected_careers = careers_for(c, u)
    if selected_careers:
        if session.get('active_career_id') not in {ca['id'] for ca in selected_careers}:
            session['active_career_id'] = selected_careers[0]['id']
    else:
        session.pop('active_career_id', None)

    sk = c.execute(
        'SELECT DISTINCT s.id,s.name FROM student_career_skills scs JOIN skills s ON s.id=scs.skill_id WHERE scs.user_id=? ORDER BY s.name',
        (u,),
    ).fetchall()
    rs = c.execute(
        'SELECT s.id,s.name,r.score,r.level FROM results r JOIN skills s ON s.id=r.skill_id WHERE r.user_id=? AND r.id IN (SELECT MAX(id) FROM results WHERE user_id=? GROUP BY skill_id) ORDER BY s.name',
        (u, u),
    ).fetchall()
    assessed_ids = {r['id'] for r in rs}
    pending_skills = [s for s in sk if s['id'] not in assessed_ids]
    all_tracked = c.execute(
        'SELECT co.id,co.title,co.platform,co.level,s.name AS skill,p.status FROM progress p JOIN courses co ON co.id=p.course_id JOIN skills s ON s.id=co.skill_id WHERE p.user_id=? ORDER BY p.updated DESC',
        (u,),
    ).fetchall()
    overall_progress = {
        'total': len(all_tracked),
        'completed': sum(1 for t in all_tracked if t['status'] == 'Completed'),
        'in_progress': sum(1 for t in all_tracked if t['status'] == 'In Progress'),
    }

    career_cards = []
    for ca in selected_careers:
        ctx = _career_workspace_context(c, u, ca, all_sk=sk, all_rs=rs, all_tracked=all_tracked)
        ws_sk_ids = {s['id'] for s in ctx['sk']}
        career_cards.append({
            'career': ca,
            'req_count': ctx['req_count'],
            'gap_counts': ctx['gap_counts'],
            'readiness_pct': ctx['readiness_pct'],
            'selected_req_cnt': sum(1 for g in ctx['gap_rows'] if g['id'] in ws_sk_ids),
            'assessed_req_cnt': sum(1 for g in ctx['gap_rows'] if g['assessed'] is not None),
            'top_skills': [g['name'] for g in ctx['gap_rows'][:4]],
            'progress_summary': ctx['progress_summary'],
        })

    active_cid = session.get('active_career_id')
    if not selected_careers:
        next_step = {
            'label': 'Explore & Select Careers',
            'href': url_for('careers_directory'),
            'icon': 'bi-compass',
        }
    elif not sk:
        next_step = {
            'label': 'Pick Your Skills',
            'href': url_for('setup', career=active_cid) if active_cid else url_for('setup'),
            'icon': 'bi-sliders',
        }
    elif pending_skills:
        first_pending = pending_skills[0]
        next_step = {
            'label': f"Take {first_pending['name']} Quiz",
            'href': url_for('test', sid=first_pending['id'], career=active_cid) if active_cid else url_for('test', sid=first_pending['id']),
            'icon': 'bi-play-circle',
        }
    else:
        resume_course = next((t for t in all_tracked if t['status'] == 'In Progress'), None)
        start_course = next((t for t in all_tracked if t['status'] == 'Not Started'), None)
        target_course = resume_course or start_course
        if target_course:
            verb = 'Resume' if resume_course else 'Start'
            title_short = target_course['title']
            if len(title_short) > 28:
                title_short = title_short[:25].rstrip() + '...'
            next_step = {
                'label': f'{verb} {title_short}',
                'href': url_for('roadmap', career=active_cid) if active_cid else url_for('roadmap'),
                'icon': 'bi-signpost-2',
            }
        else:
            next_step = {
                'label': 'Open Your Roadmap',
                'href': url_for('roadmap', career=active_cid) if active_cid else url_for('roadmap'),
                'icon': 'bi-signpost-2',
            }

    c.close()
    return render_template(
        'student/dashboard.html',
        name=session['name'],
        career_cards=career_cards,
        selected_careers=selected_careers,
        active_career_id=active_cid,
        sk=sk,
        rs=rs,
        pending_skills=pending_skills,
        progress_summary=overall_progress,
        next_step=next_step,
    )


@app.route('/student/career/<int:cid>')
@logged
@role('student')
def career_workspace(cid):
    c = db()
    u = session['uid']
    selected_careers = careers_for(c, u)
    ca = next((x for x in selected_careers if x['id'] == cid), None)
    if not ca:
        c.close()
        flash('Please select this career first to open its workspace.', 'warning')
        return redirect(url_for('dash'))

    session['active_career_id'] = cid
    ctx = _career_workspace_context(c, u, ca)
    c.close()
    return render_template(
        'student/career_workspace.html',
        name=session['name'],
        ca=ca,
        selected_careers=selected_careers,
        **ctx,
    )


_TECH_GENERAL_SKILL_NAMES = {
    'Programming', 'Systems Analysis', 'Systems Evaluation', 'Technology Design',
    'Operations Analysis', 'Quality Control Analysis', 'Troubleshooting',
    'Mathematics', 'Excel', 'Statistics', 'Data Visualization', 'Problem Solving',
}


def _career_skill_groups(c, career_row):
    """Return required skill IDs and ALL other skills ranked from closely to distantly related."""
    if not career_row:
        return [], []
    mapped_rows = c.execute(
        '''
        SELECT cs.skill_id, cs.source
        FROM career_skills cs
        JOIN skills s ON s.id = cs.skill_id
        WHERE cs.career_id = ?
        ORDER BY CASE WHEN cs.source IN ('curated', 'domain_mapped', 'starter') THEN 0 ELSE 1 END,
                 CASE cs.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 COALESCE(cs.importance, cs.required) DESC,
                 s.name
        ''',
        (career_row['id'],),
    ).fetchall()

    all_mapped = [r['skill_id'] for r in mapped_rows]
    req_ids = all_mapped[:10]
    req_set = set(req_ids)
    overflow_set = set(all_mapped[10:])

    # Skills used by other careers in the exact same IT track
    same_track_freq = {
        r['skill_id']: r['cnt']
        for r in c.execute(
            '''
            SELECT cs.skill_id, COUNT(DISTINCT ca.id) AS cnt
            FROM career_skills cs
            JOIN careers ca ON ca.id = cs.career_id
            WHERE ca.category = ? AND COALESCE(ca.is_active, 1) = 1 AND ca.id <> ?
            GROUP BY cs.skill_id
            ''',
            (career_row['category'], career_row['id']),
        ).fetchall()
    }

    # Skill co-occurrence: how many required skills of this career also co-occur on other IT roles
    cooccur_score = {}
    if req_ids:
        ph = ','.join(['?'] * len(req_ids))
        for r in c.execute(
            f'''
            SELECT cs2.skill_id, COUNT(DISTINCT cs1.career_id) AS shared_careers
            FROM career_skills cs1
            JOIN career_skills cs2 ON cs2.career_id = cs1.career_id
            WHERE cs1.skill_id IN ({ph}) AND cs1.career_id <> ?
            GROUP BY cs2.skill_id
            ''',
            list(req_ids) + [career_row['id']],
        ).fetchall():
            cooccur_score[r['skill_id']] = r['shared_careers']

    all_skills = c.execute(
        '''
        SELECT s.id, s.name,
               EXISTS (SELECT 1 FROM career_skills cs WHERE cs.skill_id=s.id AND cs.source='curated') AS is_curated_tech
        FROM skills s
        ORDER BY s.name
        '''
    ).fetchall()

    ranked = []
    for sk in all_skills:
        sid = sk['id']
        if sid in req_set:
            continue
        track_hits = same_track_freq.get(sid, 0)
        shared = cooccur_score.get(sid, 0)
        is_tech = bool(sk['is_curated_tech']) or sk['name'] in _TECH_GENERAL_SKILL_NAMES

        if sid in overflow_set or track_hits >= 2 or (track_hits >= 1 and is_tech):
            tier = 'closely'
            tier_rank = 3
        elif track_hits >= 1 or is_tech or shared >= 3:
            tier = 'related'
            tier_rank = 2
        else:
            tier = 'distant'
            tier_rank = 1

        ranked.append((tier_rank, 1 if sid in overflow_set else 0, track_hits, 1 if is_tech else 0, shared, sk['name'], sid, tier))

    # Closest first, alphabetical tiebreak
    ranked.sort(key=lambda item: (-item[0], -item[1], -item[2], -item[3], -item[4], item[5]))
    related_items = [(item[6], item[7]) for item in ranked]
    return req_ids, related_items


@app.route('/api/career/<int:cid>/skills')
@logged
@role('student')
def api_career_skills(cid):
    c = db()
    career = c.execute(
        'SELECT id, name, category, onet_code FROM careers WHERE id=? AND COALESCE(is_active, 1)=1',
        (cid,),
    ).fetchone()
    if not career:
        c.close()
        return jsonify({'error': 'Career not found'}), 404
    req_ids, related_items = _career_skill_groups(c, career)
    c.close()
    return jsonify(
        {
            'career': {
                'id': career['id'],
                'name': career['name'],
                'category': career['category'],
                'onet_code': career['onet_code'] or '',
            },
            'required_skill_ids': req_ids,
            'related_skills': [{'id': sid, 'tier': tier} for sid, tier in related_items],
        }
    )


@app.route('/setup', methods=['GET', 'POST'])
@logged
@role('student')
def setup():
    c = db()
    u = session['uid']
    careers = c.execute(
        '''
        SELECT id, name, description, onet_code, category
        FROM careers
        WHERE COALESCE(is_active, 1) = 1
        ORDER BY CASE WHEN source IN ('starter', 'curated') THEN 0 ELSE 1 END, name
        '''
    ).fetchall()
    skills = c.execute(
        'SELECT s.id, s.name, (SELECT COUNT(*) FROM questions q WHERE q.skill_id=s.id AND COALESCE(q.is_active,1)=1) AS question_cnt FROM skills s ORDER BY s.name'
    ).fetchall()
    if request.method == 'POST':
        cid = request.form.get('career', type=int)
        ids = request.form.getlist('skills')
        if not cid or not ids:
            flash('Choose a career and at least one current skill.', 'warning')
        else:
            add_student_career(c, u, cid)
            session['active_career_id'] = cid
            c.execute('DELETE FROM student_career_skills WHERE user_id=? AND career_id=?', (u, cid))
            clean_ids = sorted({int(x) for x in ids})
            if clean_ids:
                vals = ', '.join(['(?,?,?)'] * len(clean_ids))
                flat = [v for sid_val in clean_ids for v in (u, cid, sid_val)]
                c.execute(
                    f'INSERT INTO student_career_skills(user_id, career_id, skill_id) VALUES {vals} ON CONFLICT DO NOTHING',
                    flat,
                )
            c.commit()
            flash('Career and current skills saved.', 'success')
            c.close()
            return redirect(url_for('career_workspace', cid=cid))

    requested_career_id = request.args.get('career', type=int)
    selected_careers = careers_for(c, u)
    current_career = career_for(c, u, requested_career_id)
    if requested_career_id and current_career and current_career['id'] == requested_career_id:
        session['active_career_id'] = requested_career_id
    preselected_career_id = requested_career_id or (current_career['id'] if current_career else None)
    selected_career_obj = next((ca for ca in careers if ca['id'] == preselected_career_id), current_career)
    required_skill_order, related_items = _career_skill_groups(c, selected_career_obj)
    required_skill_ids = set(required_skill_order)
    selected_skill_ids = {r['id'] for r in _workspace_skill_rows(c, u, preselected_career_id)}
    skills_by_id = {s['id']: s for s in skills}
    recommended_skills = [skills_by_id[sid] for sid in required_skill_order if sid in skills_by_id]
    related_skills = [(skills_by_id[sid], tier) for sid, tier in related_items if sid in skills_by_id]
    c.close()
    return render_template(
        'student/setup.html',
        careers=careers,
        categories=CATEGORIES,
        skills=skills,
        recommended_skills=recommended_skills,
        related_skills=related_skills,
        current_career=current_career,
        selected_careers=selected_careers,
        selected_career_obj=selected_career_obj,
        preselected_career_id=preselected_career_id,
        required_skill_ids=required_skill_ids,
        selected_skill_ids=selected_skill_ids,
    )


@app.route('/assess')
@logged
@role('student')
def assess():
    c = db()
    u = session['uid']
    requested_cid = request.args.get('career', type=int)
    ca = career_for(c, u, requested_cid)
    if ca:
        session['active_career_id'] = ca['id']
    career_skill_ids = set()
    if ca:
        career_skill_ids = {
            r['skill_id']
            for r in c.execute('SELECT skill_id FROM career_skills WHERE career_id=?', (ca['id'],)).fetchall()
        }

    skills = _workspace_skill_rows(c, u, ca['id']) if ca else []
    if career_skill_ids:
        skills = sorted(skills, key=lambda s: (0 if s['id'] in career_skill_ids else 1, s['name']))

    q_counts = {}
    diff_counts = {}
    for r in c.execute('''
        SELECT skill_id,
               COALESCE(NULLIF(TRIM(difficulty_level), ''), 'Beginner') AS difficulty_level,
               COUNT(*) AS cnt
        FROM questions
        WHERE COALESCE(is_active, 1) = 1
        GROUP BY skill_id, COALESCE(NULLIF(TRIM(difficulty_level), ''), 'Beginner')
    ''').fetchall():
        sid = r['skill_id']
        diff = r['difficulty_level']
        diff_counts.setdefault(sid, {'Beginner': 0, 'Intermediate': 0, 'Advanced': 0})
        if diff in diff_counts[sid]:
            diff_counts[sid][diff] = r['cnt']
        q_counts[sid] = q_counts.get(sid, 0) + r['cnt']
    assessments_map = {
        r['skill_id']: r
        for r in c.execute('SELECT * FROM assessments').fetchall()
    }
    latest_map = {
        r['skill_id']: r
        for r in c.execute(
            'SELECT DISTINCT ON (skill_id) * FROM results WHERE user_id=? ORDER BY skill_id, id DESC',
            (u,),
        ).fetchall()
    }
    coding_skills = {s['id'] for s in skills if is_coding_skill(s['name'])}
    c.close()
    return render_template(
        'student/assess.html',
        ca=ca,
        career_skill_ids=career_skill_ids,
        skills=skills,
        q_counts=q_counts,
        diff_counts=diff_counts,
        assessments_map=assessments_map,
        latest_map=latest_map,
        coding_skills=coding_skills,
    )


@app.route('/test/<int:sid>', methods=['GET', 'POST'])
@logged
@role('student')
def test(sid):
    c = db()
    requested_cid = request.values.get('career', type=int) or request.form.get('career_id', type=int)
    ca = career_for(c, session['uid'], requested_cid)
    if ca:
        session['active_career_id'] = ca['id']
    if ca:
        allowed = c.execute(
            'SELECT s.* FROM student_career_skills scs JOIN skills s ON s.id=scs.skill_id WHERE scs.user_id=? AND scs.career_id=? AND s.id=?',
            (session['uid'], ca['id'], sid),
        ).fetchone()
    else:
        allowed = c.execute(
            'SELECT s.* FROM student_career_skills scs JOIN skills s ON s.id=scs.skill_id WHERE scs.user_id=? AND s.id=? LIMIT 1',
            (session['uid'], sid),
        ).fetchone()
    if not allowed:
        c.close()
        flash('You can only assess selected skills.', 'danger')
        return redirect(url_for('assess', career=ca['id']) if ca else url_for('assess'))

    session_key = f'test_qids_{sid}'
    coding_session_key = f'test_cids_{sid}'
    if request.method == 'POST':
        qids = session.get(session_key) or []
        cids = session.get(coding_session_key) or []
        if not qids and not cids:
            c.close()
            return redirect(url_for('results', career=ca['id']) if ca else url_for('results'))
        if qids:
            ph = ','.join('?' for _ in qids)
            qs = c.execute(
                f'SELECT * FROM questions WHERE skill_id=? AND id IN ({ph})',
                (sid, *qids),
            ).fetchall()
        else:
            qs = []
        coding_challenges = [CHALLENGES[cid] for cid in cids if cid in CHALLENGES]
    else:
        coding_challenges = get_coding_challenges_for_skill(allowed['name'])
        mcq_limit = max(1, 10 - len(coding_challenges)) if coding_challenges else 10
        qs = c.execute('''
            SELECT * FROM questions
            WHERE skill_id=? AND COALESCE(is_active, 1)=1
            ORDER BY RANDOM()
            LIMIT ?
        ''', (sid, mcq_limit)).fetchall()
        session[session_key] = [q['id'] for q in qs]
        session[coding_session_key] = [ch['id'] for ch in coding_challenges]

    assessment = c.execute('SELECT * FROM assessments WHERE skill_id=?', (sid,)).fetchone()
    if not assessment:
        c.execute(
            'INSERT OR IGNORE INTO assessments(skill_id, title, description, is_active) VALUES(?,?,?,1)',
            (sid, f"{allowed['name']} Assessment", f"Skill assessment for {allowed['name']}."),
        )
        c.commit()
        assessment = c.execute('SELECT * FROM assessments WHERE skill_id=?', (sid,)).fetchone()

    if request.method == 'POST':
        if not qs and not coding_challenges:
            c.close()
            flash('This skill assessment is currently Pending validation.', 'warning')
            return redirect(url_for('assess', career=ca['id']) if ca else url_for('assess'))
        mcq_correct = sum(
            1
            for q in qs
            if (request.form.get(str(q['id'])) or '').strip().upper() == (q['answer'] or '').strip().upper()
        )
        coding_earned = 0.0
        for ch in coding_challenges:
            cid = ch['id']
            raw_score = request.form.get(f'coding_score_{cid}')
            if raw_score is not None:
                try:
                    val = max(0.0, min(1.0, float(raw_score)))
                except (TypeError, ValueError):
                    val = 0.0
            else:
                val = 1.0 if request.form.get(f'coding_passed_{cid}') == '1' else 0.0
            coding_earned += val
        earned = mcq_correct + coding_earned
        correct = round(earned)
        total = len(qs) + len(coding_challenges)
        score = round(earned / total * 100, 2)
        lv = level(score)
        c.execute(
            'INSERT INTO results(user_id,skill_id,assessment_id,correct_count,total_questions,score,level) VALUES(?,?,?,?,?,?,?)',
            (session['uid'], sid, assessment['id'] if assessment else None, correct, total, score, lv),
        )
        c.commit()
        session.pop(session_key, None)
        session.pop(coding_session_key, None)
        session.pop('_flashes', None)
        c.close()
        flash(
            f"{allowed['name']} Assessment complete: {correct}/{total} ({score:.1f}%), assessed proficiency level {lv}/5.",
            'success',
        )
        return redirect(url_for('results', career=ca['id']) if ca else url_for('results'))
    c.close()
    return render_template(
        'student/test.html',
        skill=allowed,
        assessment=assessment,
        qs=qs,
        coding_challenges=coding_challenges,
        ca=ca,
    )


@app.route('/results')
@logged
@role('student')
def results():
    c = db()
    u = session['uid']
    requested_cid = request.args.get('career', type=int)
    selected_careers = careers_for(c, u)
    ca = career_for(c, u, requested_cid)
    if not ca:
        c.close()
        flash('Select a career first.', 'warning')
        return redirect(url_for('careers_directory'))
    if not _assessments_complete_for_career(c, u, ca['id']):
        c.close()
        flash('Complete all selected skill assessments first to unlock your personalised course roadmap.', 'warning')
        return redirect(url_for('assess', career=ca['id']))
    session['active_career_id'] = ca['id']
    rows, counts = compute_skill_gaps(c, u, ca['id'])
    assessments_complete = _assessments_complete_for_career(c, u, ca['id'])
    has_onet_ratings = any(r['importance'] is not None or r['onet_level'] is not None for r in rows)
    c.close()
    return render_template(
        'student/results.html',
        ca=ca,
        selected_careers=selected_careers,
        rows=rows,
        counts=counts,
        assessments_complete=assessments_complete,
        has_onet_ratings=has_onet_ratings,
    )


_COURSE_LEVEL_ORDER = {
    'beginner': 1,
    'basic': 1,
    'intro': 1,
    'fundamental': 1,
    'intermediate': 2,
    'advanced': 3,
}


def _build_roadmap_recs(c, u, ca):
    """Build level-ordered (Beginner -> Intermediate -> Advanced) roadmap recommendations with sequential locks."""
    req = c.execute(
        'SELECT s.id,s.name,cs.required,cs.priority FROM career_skills cs JOIN skills s ON s.id=cs.skill_id WHERE cs.career_id=?',
        (ca['id'],),
    ).fetchall()
    selected_ids = {r['id'] for r in _workspace_skill_rows(c, u, ca['id'])}
    latest_by_skill = {
        r['skill_id']: r
        for r in c.execute(
            'SELECT DISTINCT ON (skill_id) skill_id, level FROM results WHERE user_id=? ORDER BY skill_id, id DESC',
            (u,),
        ).fetchall()
    }
    gaps = []
    req_skill_names = {x['name'] for x in req}
    completed_by_skill = _completed_course_levels_by_skill(c, u)
    for x in req:
        r = latest_by_skill.get(x['id'])
        course_lv = completed_by_skill.get(x['id'], 0)
        effective_lv = max(r['level'] if r else 0, course_lv)
        if x['id'] not in selected_ids and course_lv == 0:
            gaps.append((x, 0))
        elif effective_lv < x['required']:
            gaps.append((x, effective_lv))

    all_courses = c.execute('SELECT co.*,s.name skill FROM courses co JOIN skills s ON s.id=co.skill_id').fetchall()
    courses_by_skill = {}
    for co in all_courses:
        courses_by_skill.setdefault(co['skill'], []).append(co)
    progress_map = {
        r['course_id']: r['status']
        for r in c.execute('SELECT course_id, status FROM progress WHERE user_id=?', (u,)).fetchall()
    }

    recs = []
    seen_course_ids = set()
    new_progress_ids = []
    for x, ass in sorted(gaps, key=lambda z: (z[0]['priority'] != 'High', -(z[0]['required'] - z[1]))):
        courses = courses_by_skill.get(x['name'], [])
        if not courses:
            continue
        query = SKILL_QUERY_HINTS.get(x['name'], f"{x['name']} {x['name']} skill course tutorial")
        docs = [query] + [f"{z['title']} {z['description']} {z['skill']} {z['level']}" for z in courses]
        mat = TfidfVectorizer(stop_words='english').fit_transform(docs)
        scores = cosine_similarity(mat[0:1], mat[1:]).flatten()
        ranked = sorted(zip(scores, courses), key=lambda z: z[0], reverse=True)[:2]
        for score, co in ranked:
            if co['id'] in seen_course_ids:
                continue
            seen_course_ids.add(co['id'])
            if co['id'] not in progress_map:
                new_progress_ids.append((u, co['id']))
                progress_map[co['id']] = 'Not Started'
            recs.append(
                dict(
                    id=co['id'],
                    title=co['title'],
                    description=co['description'],
                    platform=co['platform'],
                    level=co['level'],
                    url=co['url'],
                    skill=x['name'],
                    score=round(float(score), 3),
                    status=progress_map[co['id']],
                )
            )

    # Keep already-completed/in-progress courses for this career's required skills visible on the roadmap
    for co in all_courses:
        if co['id'] not in seen_course_ids and co['skill'] in req_skill_names and progress_map.get(co['id']) in ('Completed', 'In Progress'):
            seen_course_ids.add(co['id'])
            recs.append(
                dict(
                    id=co['id'],
                    title=co['title'],
                    description=co['description'],
                    platform=co['platform'],
                    level=co['level'],
                    url=co['url'],
                    skill=co['skill'],
                    score=1.0,
                    status=progress_map[co['id']],
                )
            )

    if new_progress_ids:
        values_sql = ', '.join(['(?,?)'] * len(new_progress_ids))
        flat = [v for pair in new_progress_ids for v in pair]
        c.execute(f'INSERT INTO progress(user_id,course_id) VALUES {values_sql} ON CONFLICT DO NOTHING', flat)

    recs.sort(key=lambda r: (_COURSE_LEVEL_ORDER.get((r['level'] or '').strip().lower(), 2), -r['score'], r['id']))
    for idx, item in enumerate(recs):
        item['step_num'] = idx + 1
        item['unlocked'] = idx == 0 or recs[idx - 1]['status'] == 'Completed'
    return recs


@app.route('/roadmap')
@logged
@role('student')
def roadmap():
    c = db()
    u = session['uid']
    requested_cid = request.args.get('career', type=int)
    selected_careers = careers_for(c, u)
    ca = career_for(c, u, requested_cid)
    if not ca:
        c.close()
        flash('Select a career first.', 'warning')
        return redirect(url_for('careers_directory'))
    if not _assessments_complete_for_career(c, u, ca['id']):
        c.close()
        flash('Complete all selected skill assessments first to unlock your personalised course roadmap.', 'warning')
        return redirect(url_for('assess', career=ca['id']))
    session['active_career_id'] = ca['id']
    recs = _build_roadmap_recs(c, u, ca)
    c.commit()
    c.close()
    return render_template('student/roadmap.html', ca=ca, selected_careers=selected_careers, recs=recs)


@app.route('/progress/<int:cid>', methods=['POST'])
@logged
@role('student')
def progress(cid):
    st = request.form.get('status')
    requested_cid = request.form.get('career_id', type=int) or request.args.get('career', type=int)
    if st not in ['Not Started', 'In Progress', 'Completed']:
        flash('Invalid status.', 'danger')
        return redirect(url_for('roadmap', career=requested_cid) if requested_cid else url_for('roadmap'))

    c = db()
    u = session['uid']
    ca = career_for(c, u, requested_cid)
    if ca:
        if not _assessments_complete_for_career(c, u, ca['id']):
            c.close()
            flash('Complete all selected skill assessments before tracking course progress.', 'warning')
            return redirect(url_for('assess', career=ca['id']))
        recs = _build_roadmap_recs(c, u, ca)
        target = next((r for r in recs if r['id'] == cid), None)
        if target and not target['unlocked']:
            c.close()
            flash(f"Complete Step {target['step_num'] - 1:02d} first to unlock this course.", 'warning')
            return redirect(url_for('roadmap', career=ca['id']))

    c.execute(
        'INSERT INTO progress(user_id,course_id,status) VALUES(?,?,?) ON CONFLICT(user_id,course_id) DO UPDATE SET status=excluded.status,updated=CURRENT_TIMESTAMP',
        (u, cid, st),
    )
    c.commit()
    c.close()
    flash('Progress updated.', 'success')
    return redirect(url_for('roadmap', career=ca['id']) if ca else url_for('roadmap'))


def build_question_bank_report(c, q_cat=''):
    """Compute per-skill and summary completeness metrics for the admin Question Bank report."""
    skill_filter_sql = ''
    params = []
    if q_cat:
        skill_filter_sql = '''
            WHERE EXISTS (
                SELECT 1
                FROM career_skills cs
                JOIN careers ca ON ca.id = cs.career_id
                WHERE cs.skill_id = s.id AND ca.category = ?
            )
        '''
        params.append(q_cat)

    rows = c.execute(
        f'''
        SELECT s.id, s.name,
               SUM(CASE WHEN COALESCE(q.is_active, 1)=1 AND q.id IS NOT NULL THEN 1 ELSE 0 END) AS active_cnt,
               SUM(CASE WHEN COALESCE(q.is_active, 1)=0 AND q.id IS NOT NULL THEN 1 ELSE 0 END) AS inactive_cnt,
               SUM(CASE WHEN COALESCE(q.is_active, 1)=1 AND COALESCE(NULLIF(TRIM(q.difficulty_level), ''), 'Beginner')='Beginner' THEN 1 ELSE 0 END) AS beg_cnt,
               SUM(CASE WHEN COALESCE(q.is_active, 1)=1 AND q.difficulty_level='Intermediate' THEN 1 ELSE 0 END) AS int_cnt,
               SUM(CASE WHEN COALESCE(q.is_active, 1)=1 AND q.difficulty_level='Advanced' THEN 1 ELSE 0 END) AS adv_cnt,
               (SELECT COUNT(DISTINCT cs2.career_id) FROM career_skills cs2 WHERE cs2.skill_id = s.id) AS career_cnt
        FROM skills s
        LEFT JOIN questions q ON q.skill_id = s.id
        {skill_filter_sql}
        GROUP BY s.id, s.name
        ORDER BY s.name
        ''',
        params,
    ).fetchall()

    report_rows = []
    summary = {
        'total_skills': len(rows),
        'skills_with_questions': 0,
        'skills_complete': 0,
        'skills_partial': 0,
        'skills_pending': 0,
        'total_active_questions': 0,
        'total_inactive_questions': 0,
        'beginner_total': 0,
        'intermediate_total': 0,
        'advanced_total': 0,
    }
    for r in rows:
        active_cnt = r['active_cnt'] or 0
        inactive_cnt = r['inactive_cnt'] or 0
        beg_cnt = r['beg_cnt'] or 0
        int_cnt = r['int_cnt'] or 0
        adv_cnt = r['adv_cnt'] or 0
        if beg_cnt >= 5 and int_cnt >= 5 and adv_cnt >= 5:
            status = 'Complete'
            summary['skills_complete'] += 1
        elif active_cnt > 0:
            status = 'Partial'
            summary['skills_partial'] += 1
        else:
            status = 'Pending'
            summary['skills_pending'] += 1
        if active_cnt > 0:
            summary['skills_with_questions'] += 1
        summary['total_active_questions'] += active_cnt
        summary['total_inactive_questions'] += inactive_cnt
        summary['beginner_total'] += beg_cnt
        summary['intermediate_total'] += int_cnt
        summary['advanced_total'] += adv_cnt
        report_rows.append(
            {
                'id': r['id'],
                'name': r['name'],
                'career_cnt': r['career_cnt'],
                'active_cnt': active_cnt,
                'inactive_cnt': inactive_cnt,
                'beg_cnt': beg_cnt,
                'int_cnt': int_cnt,
                'adv_cnt': adv_cnt,
                'status': status,
            }
        )
    return report_rows, summary


@app.route('/admin')
@logged
@role('admin')
def admin():
    c = db()
    career_q = request.args.get('career_q', '').strip()
    career_category = request.args.get('career_category', '').strip()
    career_page = request.args.get('career_page', 1, type=int) or 1
    career_dir = query_careers(c, q=career_q, category=career_category, page=career_page, per_page=20, include_inactive=True)
    total_careers = c.execute('SELECT COUNT(*) FROM careers').fetchone()[0]
    active_careers = c.execute('SELECT COUNT(*) FROM careers WHERE COALESCE(is_active, 1)=1').fetchone()[0]
    total_alt_titles = c.execute('SELECT COUNT(*) FROM career_alternate_titles').fetchone()[0]

    raw_users = c.execute('''
        SELECT u.id, u.name, u.email,
               (SELECT COUNT(*) FROM results r WHERE r.user_id=u.id) AS assessment_cnt
        FROM users u
        WHERE u.role='student'
        ORDER BY u.id DESC
    ''').fetchall()
    sc_names_by_user = {}
    for scr in c.execute('''
        SELECT sc.user_id, ca.name
        FROM student_career sc
        JOIN careers ca ON ca.id = sc.career_id
        WHERE COALESCE(ca.is_active, 1) = 1
        ORDER BY sc.id DESC
    ''').fetchall():
        sc_names_by_user.setdefault(scr['user_id'], [])
        if scr['name'] not in sc_names_by_user[scr['user_id']]:
            sc_names_by_user[scr['user_id']].append(scr['name'])
    users = [
        {
            'id': u_row['id'],
            'name': u_row['name'],
            'email': u_row['email'],
            'career_name': ', '.join(sc_names_by_user.get(u_row['id'], [])),
            'assessment_cnt': u_row['assessment_cnt'],
        }
        for u_row in raw_users
    ]
    courses = c.execute(
        'SELECT co.id, co.title, s.name AS skill, co.platform, co.level, co.url FROM courses co JOIN skills s ON s.id=co.skill_id ORDER BY co.id'
    ).fetchall()
    skills = c.execute('''
        SELECT s.id, s.name,
               (SELECT COUNT(*) FROM career_skills cs WHERE cs.skill_id=s.id) AS career_cnt,
               (SELECT COUNT(*) FROM questions q WHERE q.skill_id=s.id AND COALESCE(q.is_active, 1)=1) AS question_cnt,
               (SELECT COUNT(*) FROM courses co WHERE co.skill_id=s.id) AS course_cnt
        FROM skills s
        ORDER BY s.name
    ''').fetchall()

    # Question Bank filters & completeness report
    q_cat = request.args.get('q_cat', '').strip()
    q_skill = request.args.get('q_skill', type=int)
    q_diff = request.args.get('q_diff', '').strip()
    q_status = request.args.get('q_status', '').strip()
    q_search = request.args.get('q_search', '').strip()
    q_page = max(1, request.args.get('q_page', 1, type=int) or 1)
    q_per_page = 25

    completeness_rows, qb_summary = build_question_bank_report(c, q_cat=q_cat)
    global_completeness_rows, global_qb_summary = (
        (completeness_rows, qb_summary) if not q_cat else build_question_bank_report(c, q_cat='')
    )

    q_where = []
    q_params = []
    if q_cat:
        q_where.append('''EXISTS (
            SELECT 1 FROM career_skills cs JOIN careers ca ON ca.id=cs.career_id
            WHERE cs.skill_id=q.skill_id AND ca.category=?
        )''')
        q_params.append(q_cat)
    if q_skill:
        q_where.append('q.skill_id=?')
        q_params.append(q_skill)
    if q_diff in ('Beginner', 'Intermediate', 'Advanced'):
        q_where.append("COALESCE(NULLIF(TRIM(q.difficulty_level), ''), 'Beginner')=?")
        q_params.append(q_diff)
    if q_status == 'active':
        q_where.append('COALESCE(q.is_active, 1)=1')
    elif q_status == 'inactive':
        q_where.append('COALESCE(q.is_active, 1)=0')
    if q_search:
        like_term = f'%{q_search}%'
        q_where.append("(q.question LIKE ? OR COALESCE(q.topic, '') LIKE ? OR s.name LIKE ?)")
        q_params.extend([like_term, like_term, like_term])

    where_clause = ('WHERE ' + ' AND '.join(q_where)) if q_where else ''
    q_total = c.execute(
        f'SELECT COUNT(*) FROM questions q JOIN skills s ON s.id=q.skill_id {where_clause}',
        q_params,
    ).fetchone()[0]
    q_total_pages = max(1, (q_total + q_per_page - 1) // q_per_page)
    if q_page > q_total_pages:
        q_page = q_total_pages
    q_offset = (q_page - 1) * q_per_page
    questions = c.execute(
        f'''
        SELECT q.*, s.name AS skill,
               COALESCE(NULLIF(TRIM(q.difficulty_level), ''), 'Beginner') AS diff_label,
               COALESCE(q.is_active, 1) AS active_flag
        FROM questions q
        JOIN skills s ON s.id=q.skill_id
        {where_clause}
        ORDER BY s.name,
                 CASE COALESCE(NULLIF(TRIM(q.difficulty_level), ''), 'Beginner')
                     WHEN 'Beginner' THEN 1
                     WHEN 'Intermediate' THEN 2
                     ELSE 3
                 END,
                 q.id DESC
        LIMIT ? OFFSET ?
        ''',
        q_params + [q_per_page, q_offset],
    ).fetchall()

    category_skills = skills
    if q_cat:
        category_skills = [r for r in completeness_rows]

    active_tab = request.args.get('tab', '').strip()
    if not active_tab:
        if any(k in request.args for k in ('q_cat', 'q_skill', 'q_diff', 'q_status', 'q_search', 'q_page')):
            active_tab = 'questions'
        else:
            active_tab = 'careers'

    c.close()
    return render_template(
        'admin/dashboard.html',
        users=users,
        courses=courses,
        total_careers=total_careers,
        active_careers=active_careers,
        total_alt_titles=total_alt_titles,
        career_dir=career_dir,
        career_q=career_q,
        career_category=career_category,
        categories=CATEGORIES,
        skills=skills,
        category_skills=category_skills,
        questions=questions,
        completeness_rows=completeness_rows,
        qb_summary=qb_summary,
        global_qb_summary=global_qb_summary,
        q_cat=q_cat,
        q_skill=q_skill,
        q_diff=q_diff,
        q_status=q_status,
        q_search=q_search,
        q_page=q_page,
        q_total=q_total,
        q_total_pages=q_total_pages,
        q_per_page=q_per_page,
        active_tab=active_tab,
    )


@app.route('/admin/skill', methods=['POST'])
@logged
@role('admin')
def add_skill():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Enter a skill name.', 'danger')
    else:
        c = db()
        c.execute('INSERT OR IGNORE INTO skills(name) VALUES(?)', (name,))
        c.commit()
        c.close()
        flash(f'Skill "{name}" saved.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/course', methods=['GET', 'POST'])
@logged
@role('admin')
def add_course():
    c = db()
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    if request.method == 'POST':
        c.execute(
            'INSERT INTO courses(title,description,platform,skill_id,level,url) VALUES(?,?,?,?,?,?)',
            (request.form['title'], request.form['description'], request.form['platform'], int(request.form['skill']), request.form['level'], request.form['url']),
        )
        c.commit()
        c.close()
        flash('Course added.', 'success')
        return redirect(url_for('admin'))
    c.close()
    return render_template('admin/add_course.html', skills=skills)


def _save_career_alt_titles(c, cid, raw_alt_titles):
    """Replace admin-managed alternate titles for a career while preserving non-empty entries."""
    c.execute('DELETE FROM career_alternate_titles WHERE career_id=?', (cid,))
    seen = set()
    for line in (raw_alt_titles or '').replace(',', '\n').splitlines():
        title = line.strip()
        if title and title.lower() not in seen:
            seen.add(title.lower())
            c.execute(
                'INSERT OR IGNORE INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?)',
                (cid, title, '', 'admin'),
            )


@app.route('/admin/career', methods=['GET', 'POST'])
@logged
@role('admin')
def add_career():
    c = db()
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    if request.method == 'POST':
        name = request.form['name'].strip()
        desc = request.form.get('description', '').strip()
        resp = request.form.get('responsibilities', '').strip()
        onet_code = request.form.get('onet_code', '').strip() or None
        edu = request.form.get('education_level', '').strip()
        category = request.form.get('category', '').strip() or classify_category(onet_code or '', name)
        is_active = 1 if request.form.get('is_active') else 0
        cur = c.execute(
            'INSERT INTO careers(name,description,onet_code,category,source,education_level,responsibilities,is_active) VALUES(?,?,?,?,?,?,?,?) RETURNING id',
            (name, desc, onet_code, category, 'admin', edu, resp, is_active),
        )
        cid = cur.fetchone()[0]
        _save_career_alt_titles(c, cid, request.form.get('alt_titles', ''))
        for s in skills:
            if request.form.get(f's{s["id"]}'):
                c.execute(
                    'INSERT INTO career_skills(career_id,skill_id,required,priority,source) VALUES(?,?,?,?,?)',
                    (cid, s['id'], int(request.form.get(f'l{s["id"]}', 3)), request.form.get(f'p{s["id"]}', 'Medium'), 'admin'),
                )
        c.commit()
        c.close()
        flash('Career added.', 'success')
        return redirect(url_for('admin'))
    c.close()
    return render_template(
        'admin/add_career.html',
        skills=skills,
        categories=CATEGORIES,
        education_options=EDUCATION_LEVEL_ORDER,
        career=None,
        mapped={},
        alt_titles_text='',
    )


@app.route('/admin/career/<int:cid>/edit', methods=['GET', 'POST'])
@logged
@role('admin')
def edit_career(cid):
    c = db()
    career = c.execute('SELECT * FROM careers WHERE id=?', (cid,)).fetchone()
    if not career:
        c.close()
        flash('Career not found.', 'warning')
        return redirect(url_for('admin'))
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    if request.method == 'POST':
        name = request.form['name'].strip()
        desc = request.form.get('description', '').strip()
        resp = request.form.get('responsibilities', '').strip()
        onet_code = request.form.get('onet_code', '').strip() or None
        edu = request.form.get('education_level', '').strip()
        category = request.form.get('category', '').strip() or classify_category(onet_code or '', name)
        is_active = 1 if request.form.get('is_active') else 0
        c.execute(
            'UPDATE careers SET name=?, description=?, onet_code=?, category=?, education_level=?, responsibilities=?, is_active=? WHERE id=?',
            (name, desc, onet_code, category, edu, resp, is_active, cid),
        )
        _save_career_alt_titles(c, cid, request.form.get('alt_titles', ''))
        existing_map = {
            r['skill_id']: r for r in c.execute('SELECT * FROM career_skills WHERE career_id=?', (cid,)).fetchall()
        }
        c.execute('DELETE FROM career_skills WHERE career_id=?', (cid,))
        for s in skills:
            if request.form.get(f's{s["id"]}'):
                prev = existing_map.get(s['id'])
                req_lv = int(request.form.get(f'l{s["id"]}', 3))
                prio = request.form.get(f'p{s["id"]}', 'Medium')
                imp = prev['importance'] if prev else None
                olv = prev['onet_level'] if prev else None
                src = prev['source'] if (prev and prev['required'] == req_lv and prev['priority'] == prio) else 'admin'
                c.execute(
                    'INSERT INTO career_skills(career_id,skill_id,required,priority,importance,onet_level,source) VALUES(?,?,?,?,?,?,?)',
                    (cid, s['id'], req_lv, prio, imp, olv, src),
                )
        c.commit()
        c.close()
        flash('Career and skill mappings updated.', 'success')
        return redirect(url_for('admin'))

    mapped = {
        r['skill_id']: r for r in c.execute('SELECT * FROM career_skills WHERE career_id=?', (cid,)).fetchall()
    }
    alt_rows = c.execute('SELECT title FROM career_alternate_titles WHERE career_id=? ORDER BY title', (cid,)).fetchall()
    alt_titles_text = '\n'.join(r['title'] for r in alt_rows)
    c.close()
    return render_template(
        'admin/add_career.html',
        skills=skills,
        categories=CATEGORIES,
        education_options=EDUCATION_LEVEL_ORDER,
        career=career,
        mapped=mapped,
        alt_titles_text=alt_titles_text,
    )


@app.route('/admin/career/<int:cid>/toggle', methods=['POST'])
@logged
@role('admin')
def toggle_career(cid):
    c = db()
    career = c.execute('SELECT id, name, is_active FROM careers WHERE id=?', (cid,)).fetchone()
    if not career:
        c.close()
        flash('Career not found.', 'warning')
    else:
        new_state = 0 if career['is_active'] else 1
        c.execute('UPDATE careers SET is_active=? WHERE id=?', (new_state, cid))
        c.commit()
        c.close()
        flash(f'Career "{career["name"]}" is now {"active" if new_state else "deactivated"}.', 'success')
    return redirect(url_for('admin', career_q=request.args.get('career_q', ''), career_category=request.args.get('career_category', ''), career_page=request.args.get('career_page', 1)))


def _parse_question_form(form):
    """Validate and extract question form fields cleanly for add and edit routes."""
    sid = int(form['skill'])
    q_text = form.get('question', '').strip()
    opt_a = form.get('a', '').strip()
    opt_b = form.get('b', '').strip()
    opt_c = form.get('c', '').strip()
    opt_d = form.get('d', '').strip()
    ans = form.get('answer', 'A').strip().upper()
    diff = form.get('difficulty_level', 'Beginner').strip()
    topic = form.get('topic', '').strip()
    explanation = form.get('explanation', '').strip()
    is_active = 1 if form.get('is_active', '1') in ('1', 'on', 'true', 'yes') else 0
    if ans not in ('A', 'B', 'C', 'D'):
        ans = 'A'
    if diff not in ('Beginner', 'Intermediate', 'Advanced'):
        diff = 'Beginner'
    return sid, q_text, opt_a, opt_b, opt_c, opt_d, ans, diff, topic, explanation, is_active


@app.route('/admin/question', methods=['GET', 'POST'])
@logged
@role('admin')
def add_question():
    c = db()
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    pre_skill = request.args.get('skill_id', type=int)
    if request.method == 'POST':
        sid, q_text, opt_a, opt_b, opt_c, opt_d, ans, diff, topic, explanation, is_active = _parse_question_form(request.form)
        if not q_text or not all([opt_a, opt_b, opt_c, opt_d]):
            c.close()
            flash('Question text and all four options are required.', 'warning')
            return render_template('admin/add_question.html', skills=skills, q=None, pre_skill=sid, mode='add')
        try:
            c.execute(
                '''
                INSERT INTO questions(skill_id,question,a,b,c,d,answer,explanation,difficulty_level,topic,is_active)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
                ''',
                (sid, q_text, opt_a, opt_b, opt_c, opt_d, ans, explanation, diff, topic, is_active),
            )
            c.execute(
                'INSERT OR IGNORE INTO assessments(skill_id, title, description, is_active) VALUES(?,?,?,1)',
                (sid, f"{c.execute('SELECT name FROM skills WHERE id=?', (sid,)).fetchone()['name']} Assessment", ''),
            )
            c.commit()
            c.close()
            flash('Question added to bank.', 'success')
            return redirect(url_for('admin', tab='questions', q_skill=sid))
        except IntegrityError:
            c.rollback()
            c.close()
            flash('A question with that exact text already exists for the selected skill.', 'danger')
            return render_template('admin/add_question.html', skills=skills, q=None, pre_skill=sid, mode='add')
    c.close()
    return render_template('admin/add_question.html', skills=skills, q=None, pre_skill=pre_skill, mode='add')


@app.route('/admin/question/<int:qid>/edit', methods=['GET', 'POST'])
@logged
@role('admin')
def edit_question(qid):
    c = db()
    q_row = c.execute('SELECT * FROM questions WHERE id=?', (qid,)).fetchone()
    if not q_row:
        c.close()
        flash('Question not found.', 'danger')
        return redirect(url_for('admin', tab='questions'))
    skills = c.execute('SELECT * FROM skills ORDER BY name').fetchall()
    if request.method == 'POST':
        sid, q_text, opt_a, opt_b, opt_c, opt_d, ans, diff, topic, explanation, is_active = _parse_question_form(request.form)
        if not q_text or not all([opt_a, opt_b, opt_c, opt_d]):
            c.close()
            flash('Question text and all four options are required.', 'warning')
            return render_template('admin/add_question.html', skills=skills, q=q_row, pre_skill=sid, mode='edit')
        try:
            c.execute(
                '''
                UPDATE questions
                SET skill_id=?, question=?, a=?, b=?, c=?, d=?, answer=?,
                    explanation=?, difficulty_level=?, topic=?, is_active=?
                WHERE id=?
                ''',
                (sid, q_text, opt_a, opt_b, opt_c, opt_d, ans, explanation, diff, topic, is_active, qid),
            )
            c.commit()
            c.close()
            flash('Question updated.', 'success')
            return redirect(url_for('admin', tab='questions', q_skill=sid))
        except IntegrityError:
            c.rollback()
            c.close()
            flash('Another question with that exact text already exists for the selected skill.', 'danger')
            return render_template('admin/add_question.html', skills=skills, q=q_row, pre_skill=sid, mode='edit')
    c.close()
    return render_template('admin/add_question.html', skills=skills, q=q_row, pre_skill=q_row['skill_id'], mode='edit')


@app.route('/admin/question/<int:qid>/toggle', methods=['POST'])
@logged
@role('admin')
def toggle_question(qid):
    c = db()
    q_row = c.execute('SELECT id, skill_id, COALESCE(is_active, 1) AS active_flag FROM questions WHERE id=?', (qid,)).fetchone()
    if not q_row:
        c.close()
        flash('Question not found.', 'danger')
        return redirect(url_for('admin', tab='questions'))
    new_state = 0 if q_row['active_flag'] == 1 else 1
    c.execute('UPDATE questions SET is_active=? WHERE id=?', (new_state, qid))
    c.commit()
    c.close()
    flash('Question activated.' if new_state == 1 else 'Question deactivated.', 'info')
    return redirect(
        url_for(
            'admin',
            tab='questions',
            q_cat=request.form.get('q_cat', ''),
            q_skill=request.form.get('q_skill') or None,
            q_diff=request.form.get('q_diff', ''),
            q_status=request.form.get('q_status', ''),
            q_search=request.form.get('q_search', ''),
            q_page=request.form.get('q_page', 1),
        )
    )


@app.route('/admin/question/<int:qid>/delete', methods=['POST'])
@logged
@role('admin')
def delete_question(qid):
    c = db()
    c.execute('DELETE FROM questions WHERE id=?', (qid,))
    c.commit()
    c.close()
    flash('Question deleted.', 'info')
    return redirect(
        url_for(
            'admin',
            tab='questions',
            q_cat=request.form.get('q_cat', ''),
            q_skill=request.form.get('q_skill') or None,
            q_diff=request.form.get('q_diff', ''),
            q_status=request.form.get('q_status', ''),
            q_search=request.form.get('q_search', ''),
            q_page=request.form.get('q_page', 1),
        )
    )


if __name__ == '__main__':
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        init()
    app.run(debug=True)
