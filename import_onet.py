"""Import official O*NET occupation, skill, task, education, software, and alternate-title CSVs into CareerPath SQLite.

Place the O*NET CSV package files in data/onet/:
- occupation_data.csv (or Occupation Data.csv)
- essential_skills.csv & transferable_skills.csv (or Skills.csv)
- job_titles.csv (optional, for alternate job titles)
- sample_of_reported_titles.csv (optional, for reported alternate titles)
- software_skills.csv (optional, for workplace software/technology examples)
- task_statements.csv (optional, for official occupation responsibilities)
- education.csv (optional, for official required education level distribution)

Run:
    python import_onet.py --dir data/onet
"""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import re
from db_compat import get_connection

from curated_careers import sync_curated_careers

ROOT = Path(__file__).resolve().parent
ARCHIVE_DB = ROOT / 'backups' / 'career_learning.db'

CATEGORIES = [
    'Technology and IT',
    'Healthcare and Medicine',
    'Engineering and Architecture',
    'Business and Finance',
    'Education and Research',
    'Law and Public Services',
    'Arts, Media and Design',
    'Science',
    'Agriculture and Environment',
    'Manufacturing',
    'Construction',
    'Sales and Marketing',
    'Hospitality and Tourism',
    'Transportation and Logistics',
    'Other professional and technical occupations',
]

EDUCATION_CATEGORY_LABELS = {
    '1': 'High School / GED',
    '2': 'High School / GED',
    '3': 'Post-Secondary Certificate',
    '4': 'Post-Secondary Certificate',
    '5': "Associate's Degree",
    '6': "Bachelor's Degree",
    '7': "Bachelor's Degree",
    '8': "Master's Degree",
    '9': "Master's Degree",
    '10': 'Doctoral / Professional Degree',
    '11': 'Doctoral / Professional Degree',
    '12': 'Doctoral / Professional Degree',
}

EDUCATION_LEVEL_ORDER = [
    'High School / GED',
    'Post-Secondary Certificate',
    "Associate's Degree",
    "Bachelor's Degree",
    "Master's Degree",
    'Doctoral / Professional Degree',
]


def norm(s):
    return re.sub(r'[^a-z0-9]+', '', str(s or '').strip().lower())


def classify_category(onet_code, title):
    """Map an O*NET-SOC code and occupation title into one of the 15 CareerPath categories."""
    c = (onet_code or '').strip()
    t = (title or '').lower()
    major = c[:2] if len(c) >= 2 and c[:2].isdigit() else ''

    tech_keywords = (
        'software', 'computer', 'web developer', 'database', 'network ',
        'cybersecurity', 'information security', 'cloud', 'it ', 'data scientist',
        'data analyst', 'python developer', 'bioinformatics', 'health informatics',
        'telecommunications', 'robotics', 'programmer',
    )
    if any(k in t for k in tech_keywords) and major in ('', '11', '13', '15', '43', '49'):
        return 'Technology and IT'
    if major == '15':
        return 'Technology and IT'
    if major in ('29', '31') or (
        major in ('', '11', '21')
        and any(k in t for k in ('medical', 'health services manager', 'nurse', 'therapist', 'clinical', 'pharmac', 'dental', 'physician', 'surgeon', 'veterinar'))
    ):
        return 'Healthcare and Medicine'
    if major == '17' or (major in ('', '11') and ('architect' in t or 'engineering manager' in t)):
        return 'Engineering and Architecture'
    if major == '41' or (
        major in ('', '11', '13')
        and any(k in t for k in ('marketing', 'advertising', 'sales', 'public relations', 'fundrais', 'market research', 'merchandis', 'real estate broker', 'real estate sales'))
    ):
        return 'Sales and Marketing'
    if major == '45' or (
        major in ('', '11', '13', '19', '37')
        and any(k in t for k in ('environment', 'sustainability', 'conservation', 'forestry', 'agricult', 'soil', 'farm', 'fish', 'horticult', 'landscap', 'hydrolog', 'climate', 'natural resources', 'wildlife', 'zoolog', 'botan', 'logging'))
    ):
        return 'Agriculture and Environment'
    if major == '25' or (major in ('', '11') and 'education' in t):
        return 'Education and Research'
    if major == '19':
        return 'Science'
    if major in ('21', '23', '33', '55') or (
        major in ('', '11')
        and any(k in t for k in ('legislator', 'emergency management', 'social and community', 'postmaster'))
    ):
        return 'Law and Public Services'
    if major == '27':
        return 'Arts, Media and Design'
    if major == '47' or (major in ('', '11') and 'construction' in t):
        return 'Construction'
    if major in ('35', '39') or (
        major in ('', '11')
        and any(k in t for k in ('lodging', 'food service', 'entertainment', 'gaming', 'gambling', 'spa'))
    ):
        return 'Hospitality and Tourism'
    if major == '53' or (
        major in ('', '11', '13', '43', '49')
        and any(k in t for k in ('logistic', 'transportation', 'supply chain', 'shipping', 'freight', 'aviation', 'pilot', 'dispatch', 'cargo', 'rail', 'maritime', 'air traffic'))
    ):
        return 'Transportation and Logistics'
    if major in ('49', '51') or (
        major in ('', '11')
        and any(k in t for k in ('industrial production', 'manufacturing', 'quality control'))
    ):
        return 'Manufacturing'
    if major in ('', '11', '13', '43'):
        return 'Business and Finance'
    return 'Other professional and technical occupations'


def read_rows(path):
    """Read a CSV/TSV file with encoding fallback and dialect detection."""
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        sample = f.read(8192)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',\t;')
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(f, dialect=dialect))


def get(row, *names):
    lookup = {norm(k): v for k, v in row.items()}
    for name in names:
        key = norm(name)
        if key in lookup and str(lookup[key]).strip():
            return str(lookup[key]).strip()
    return ''


def _table_columns(c, table_name):
    return {
        r[0]
        for r in c.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=?",
            (table_name,),
        ).fetchall()
    }


def ensure_schema(c):
    """Ensure base and extended O*NET tables/columns exist without dropping any records."""
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id SERIAL PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT DEFAULT 'student');
    CREATE TABLE IF NOT EXISTS careers(id SERIAL PRIMARY KEY,name TEXT,description TEXT);
    CREATE TABLE IF NOT EXISTS skills(id SERIAL PRIMARY KEY,name TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS career_skills(career_id INTEGER,skill_id INTEGER,required INTEGER,priority TEXT,PRIMARY KEY(career_id,skill_id));
    CREATE TABLE IF NOT EXISTS questions(id SERIAL PRIMARY KEY,skill_id INTEGER,question TEXT,a TEXT,b TEXT,c TEXT,d TEXT,answer TEXT);
    CREATE TABLE IF NOT EXISTS courses(id SERIAL PRIMARY KEY,title TEXT,description TEXT,platform TEXT,skill_id INTEGER,level TEXT,url TEXT);
    CREATE TABLE IF NOT EXISTS student_career(id SERIAL PRIMARY KEY,user_id INTEGER,career_id INTEGER);
    CREATE TABLE IF NOT EXISTS student_skills(user_id INTEGER,skill_id INTEGER,PRIMARY KEY(user_id,skill_id));
    CREATE TABLE IF NOT EXISTS results(id SERIAL PRIMARY KEY,user_id INTEGER,skill_id INTEGER,score DOUBLE PRECISION,level INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS assessments(
        id SERIAL PRIMARY KEY,
        skill_id INTEGER UNIQUE,
        title TEXT,
        description TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS progress(user_id INTEGER,course_id INTEGER,status TEXT DEFAULT 'Not Started',updated TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(user_id,course_id));
    CREATE TABLE IF NOT EXISTS career_alternate_titles(
        id SERIAL PRIMARY KEY,
        career_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        short_title TEXT DEFAULT '',
        source TEXT DEFAULT 'onet_job_titles',
        UNIQUE(career_id, title)
    );
    CREATE TABLE IF NOT EXISTS career_software_skills(
        id SERIAL PRIMARY KEY,
        career_id INTEGER NOT NULL,
        example TEXT NOT NULL,
        category TEXT DEFAULT '',
        hot_technology TEXT DEFAULT 'N',
        in_demand TEXT DEFAULT 'N',
        UNIQUE(career_id, example)
    );
    CREATE TABLE IF NOT EXISTS data_sources(
        id SERIAL PRIMARY KEY,
        source TEXT,
        version TEXT,
        imported_at TEXT DEFAULT CURRENT_TIMESTAMP,
        records INTEGER
    );
    ''')

    career_cols = _table_columns(c, 'careers')
    if 'onet_code' not in career_cols:
        c.execute('ALTER TABLE careers ADD COLUMN onet_code TEXT')
    if 'category' not in career_cols:
        c.execute("ALTER TABLE careers ADD COLUMN category TEXT DEFAULT 'Other professional and technical occupations'")
    if 'source' not in career_cols:
        c.execute("ALTER TABLE careers ADD COLUMN source TEXT DEFAULT 'starter'")
    if 'education_level' not in career_cols:
        c.execute("ALTER TABLE careers ADD COLUMN education_level TEXT DEFAULT ''")
    if 'responsibilities' not in career_cols:
        c.execute("ALTER TABLE careers ADD COLUMN responsibilities TEXT DEFAULT ''")
    if 'is_active' not in career_cols:
        c.execute('ALTER TABLE careers ADD COLUMN is_active INTEGER DEFAULT 1')

    cs_cols = _table_columns(c, 'career_skills')
    if 'importance' not in cs_cols:
        c.execute('ALTER TABLE career_skills ADD COLUMN importance DOUBLE PRECISION')
    if 'onet_level' not in cs_cols:
        c.execute('ALTER TABLE career_skills ADD COLUMN onet_level DOUBLE PRECISION')
    if 'source' not in cs_cols:
        c.execute("ALTER TABLE career_skills ADD COLUMN source TEXT DEFAULT 'app'")

    q_cols = _table_columns(c, 'questions')
    if 'explanation' not in q_cols:
        c.execute("ALTER TABLE questions ADD COLUMN explanation TEXT DEFAULT ''")
    if 'difficulty_level' not in q_cols:
        c.execute("ALTER TABLE questions ADD COLUMN difficulty_level TEXT DEFAULT 'Beginner'")
    if 'topic' not in q_cols:
        c.execute("ALTER TABLE questions ADD COLUMN topic TEXT DEFAULT ''")
    if 'is_active' not in q_cols:
        c.execute('ALTER TABLE questions ADD COLUMN is_active INTEGER DEFAULT 1')

    res_cols = _table_columns(c, 'results')
    if 'assessment_id' not in res_cols:
        c.execute('ALTER TABLE results ADD COLUMN assessment_id INTEGER')
    if 'correct_count' not in res_cols:
        c.execute('ALTER TABLE results ADD COLUMN correct_count INTEGER DEFAULT 0')
    if 'total_questions' not in res_cols:
        c.execute('ALTER TABLE results ADD COLUMN total_questions INTEGER DEFAULT 0')

    c.executescript('''
    CREATE INDEX IF NOT EXISTS idx_careers_onet_code ON careers(onet_code);
    CREATE INDEX IF NOT EXISTS idx_careers_category ON careers(category);
    CREATE INDEX IF NOT EXISTS idx_careers_active ON careers(is_active);
    CREATE INDEX IF NOT EXISTS idx_careers_edu ON careers(education_level);
    CREATE INDEX IF NOT EXISTS idx_careers_name ON careers(name);
    CREATE INDEX IF NOT EXISTS idx_alt_career ON career_alternate_titles(career_id);
    CREATE INDEX IF NOT EXISTS idx_alt_title ON career_alternate_titles(title);
    CREATE INDEX IF NOT EXISTS idx_soft_career ON career_software_skills(career_id);
    CREATE INDEX IF NOT EXISTS idx_questions_skill ON questions(skill_id);
    CREATE INDEX IF NOT EXISTS idx_questions_active ON questions(is_active);
    CREATE INDEX IF NOT EXISTS idx_questions_diff ON questions(difficulty_level);
    CREATE UNIQUE INDEX IF NOT EXISTS idx_questions_unique ON questions(skill_id, lower(trim(question)));
    CREATE INDEX IF NOT EXISTS idx_results_user_skill ON results(user_id, skill_id);
    ''')

    c.execute('UPDATE questions SET is_active=1 WHERE is_active IS NULL')
    c.execute("UPDATE questions SET difficulty_level='Beginner' WHERE COALESCE(difficulty_level, '')=''")
    # Ensure every skill has an assessment record and backfill assessment_id on results
    c.execute('''
        INSERT OR IGNORE INTO assessments(skill_id, title, description, is_active)
        SELECT s.id, s.name || ' Assessment', 'Skill proficiency assessment for ' || s.name, 1
        FROM skills s
    ''')
    c.execute('''
        UPDATE results
        SET assessment_id = (SELECT a.id FROM assessments a WHERE a.skill_id = results.skill_id)
        WHERE assessment_id IS NULL
    ''')

    c.execute('UPDATE careers SET is_active=1 WHERE is_active IS NULL')
    for row in c.execute('SELECT id, name, onet_code, category FROM careers').fetchall():
        if not row[3] or row[3] == 'Other professional and technical occupations':
            cat = classify_category(row[2] or '', row[1])
            c.execute('UPDATE careers SET category=? WHERE id=?', (cat, row[0]))


def main():
    p = argparse.ArgumentParser(description='Import official O*NET occupations, skills, tasks, education, and alternate titles')
    p.add_argument('--dir', default=str(ROOT / 'data' / 'onet'), help='Folder containing O*NET CSV files')
    p.add_argument('--min-importance', type=float, default=2.0, help='Minimum O*NET IM (1-5) rating to associate a skill (default 2.0)')
    args = p.parse_args()
    folder = Path(args.dir)

    occ_file = next((x for x in folder.glob('*') if norm(x.stem) in {'occupationdata', 'occupation'}), None)
    if not occ_file:
        raise SystemExit('Could not find occupation_data.csv (or Occupation Data.csv) in: ' + str(folder))

    skill_files = [
        x for x in sorted(folder.glob('*'))
        if norm(x.stem) in {'skills', 'essentialskills', 'transferableskills'}
    ]
    if not skill_files:
        raise SystemExit('Could not find essential_skills.csv / transferable_skills.csv (or Skills.csv) in: ' + str(folder))

    job_titles_file = next((x for x in folder.glob('*') if norm(x.stem) in {'jobtitles', 'alternatetitles'}), None)
    reported_titles_file = next((x for x in folder.glob('*') if norm(x.stem) == 'sampleofreportedtitles'), None)
    software_file = next((x for x in folder.glob('*') if norm(x.stem) in {'softwareskills', 'technology_skills', 'technologyskills'}), None)
    task_file = next((x for x in folder.glob('*') if norm(x.stem) in {'taskstatements', 'tasks'}), None)
    edu_file = next((x for x in folder.glob('*') if norm(x.stem) in {'education', 'educationtrainingandexperience'}), None)

    c = get_connection()
    ensure_schema(c)

    # Pre-aggregate official O*NET responsibilities (Core tasks first, max 8 per occupation)
    tasks_by_code = defaultdict(list)
    if task_file:
        raw_tasks = defaultdict(list)
        for row in read_rows(task_file):
            code = get(row, 'O*NET-SOC Code')
            task_txt = get(row, 'Task')
            task_type = get(row, 'Task Type')
            if code and task_txt:
                raw_tasks[code].append((0 if task_type == 'Core' else 1, task_txt))
        for code, tlist in raw_tasks.items():
            tlist.sort(key=lambda z: z[0])
            tasks_by_code[code] = '\n'.join(t for _, t in tlist[:8])

    # Pre-aggregate official O*NET dominant education level (Element 2.D.1, RL scale)
    edu_by_code = {}
    if edu_file:
        edu_dist = defaultdict(lambda: defaultdict(float))
        for row in read_rows(edu_file):
            if get(row, 'Element ID') != '2.D.1' or get(row, 'Scale ID').upper() != 'RL':
                continue
            if get(row, 'Recommend Suppress') == 'Y':
                continue
            code = get(row, 'O*NET-SOC Code')
            cat_id = get(row, 'Category')
            raw_val = get(row, 'Data Value')
            label = EDUCATION_CATEGORY_LABELS.get(cat_id)
            if not code or not label or not raw_val:
                continue
            try:
                edu_dist[code][label] += float(raw_val)
            except ValueError:
                continue
        for code, dist in edu_dist.items():
            if dist:
                best_label, best_pct = max(dist.items(), key=lambda kv: kv[1])
                if best_pct > 0:
                    edu_by_code[code] = best_label

    # 1. Import all O*NET occupations
    occupations = read_rows(occ_file)
    occ_map = {}
    for row in occupations:
        code = get(row, 'O*NET-SOC Code', 'O*NET SOC Code', 'Occupation Code', 'Code')
        title = get(row, 'Title', 'Occupation Title', 'Name')
        desc = get(row, 'Description', 'Occupation Description')
        if not code or not title:
            continue
        category = classify_category(code, title)
        resp = tasks_by_code.get(code, '')
        edu = edu_by_code.get(code, '')
        found = c.execute('SELECT id FROM careers WHERE onet_code=?', (code,)).fetchone()
        if not found:
            found = c.execute('SELECT id FROM careers WHERE lower(name)=lower(?)', (title,)).fetchone()
        if found:
            cid = found[0]
            c.execute(
                '''
                UPDATE careers
                SET name=?, description=?, onet_code=?, category=?, source='onet',
                    education_level=CASE WHEN ? != '' THEN ? ELSE education_level END,
                    responsibilities=CASE WHEN ? != '' THEN ? ELSE responsibilities END
                WHERE id=?
                ''',
                (title, desc, code, category, edu, edu, resp, resp, cid),
            )
        else:
            cur = c.execute(
                '''
                INSERT INTO careers(name, description, onet_code, category, source, education_level, responsibilities, is_active)
                VALUES(?,?,?,?,?,?,?,1)
                RETURNING id
                ''',
                (title, desc, code, category, 'onet', edu, resp),
            )
            cid = cur.fetchone()[0]
        occ_map[code] = cid

    # 2. Aggregate O*NET Importance (IM, 1-5) and Level (LV, 0-7) per (code, skill)
    skill_metrics = defaultdict(lambda: {'im': None, 'lv': None})
    for sf in skill_files:
        for row in read_rows(sf):
            code = get(row, 'O*NET-SOC Code', 'O*NET SOC Code', 'Occupation Code', 'Code')
            if code not in occ_map:
                continue
            skill = get(row, 'Element Name', 'Skill', 'Skill Name', 'Descriptor')
            scale = get(row, 'Scale ID', 'Scale').upper()
            raw = get(row, 'Data Value', 'Value', 'Importance')
            if not skill or not raw:
                continue
            if get(row, 'Recommend Suppress') == 'Y' or get(row, 'Not Relevant') == 'Y':
                continue
            try:
                val = float(raw)
            except ValueError:
                continue
            if scale in {'IM', 'IMPORTANCE'}:
                skill_metrics[(code, skill)]['im'] = val
            elif scale in {'LV', 'LEVEL'}:
                skill_metrics[(code, skill)]['lv'] = val

    skill_id_cache = {r[1]: r[0] for r in c.execute('SELECT id, name FROM skills').fetchall()}

    def get_skill_id(name):
        if name not in skill_id_cache:
            c.execute('INSERT OR IGNORE INTO skills(name) VALUES(?)', (name,))
            skill_id_cache[name] = c.execute('SELECT id FROM skills WHERE name=?', (name,)).fetchone()[0]
        return skill_id_cache[name]

    imported_skills = 0
    for (code, skill_name), m in skill_metrics.items():
        if m['im'] is None or m['im'] < args.min_importance:
            continue
        # Documented project mapping: O*NET Importance (1.0-5.0) rounded to 1-5 scale.
        required = max(1, min(5, int(round(m['im']))))
        priority = 'High' if required >= 4 else ('Medium' if required >= 3 else 'Low')
        sid = get_skill_id(skill_name)
        c.execute(
            '''
            INSERT INTO career_skills(career_id, skill_id, required, priority, importance, onet_level, source)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(career_id, skill_id) DO UPDATE SET
                required=excluded.required,
                priority=excluded.priority,
                importance=excluded.importance,
                onet_level=excluded.onet_level,
                source=excluded.source
            ''',
            (occ_map[code], sid, required, priority, round(m['im'], 2), round(m['lv'], 2) if m['lv'] is not None else None, 'onet'),
        )
        imported_skills += 1

    # 3. Import alternate job titles without creating duplicate career rows
    alt_imported = 0
    if job_titles_file:
        for row in read_rows(job_titles_file):
            code = get(row, 'O*NET-SOC Code')
            if code not in occ_map:
                continue
            alt = get(row, 'Job Title', 'Alternate Title')
            short = get(row, 'Short Title')
            if not alt:
                continue
            c.execute(
                'INSERT OR IGNORE INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?)',
                (occ_map[code], alt, short, 'onet_job_titles'),
            )
            alt_imported += 1

    if reported_titles_file:
        for row in read_rows(reported_titles_file):
            code = get(row, 'O*NET-SOC Code')
            if code not in occ_map:
                continue
            alt = get(row, 'Reported Job Title')
            if not alt:
                continue
            c.execute(
                'INSERT OR IGNORE INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?)',
                (occ_map[code], alt, '', 'onet_reported_titles'),
            )
            alt_imported += 1

    # 4. Import workplace software & technology skills (deduplicated per career + example)
    soft_imported = 0
    if software_file:
        for row in read_rows(software_file):
            code = get(row, 'O*NET-SOC Code')
            if code not in occ_map:
                continue
            example = get(row, 'Workplace Example', 'Example')
            cat_name = get(row, 'Element Name', 'Commodity Title')
            hot = get(row, 'Hot Technology') or 'N'
            demand = get(row, 'In Demand') or 'N'
            if not example:
                continue
            c.execute(
                '''
                INSERT INTO career_software_skills(career_id, example, category, hot_technology, in_demand)
                VALUES(?,?,?,?,?)
                ON CONFLICT(career_id, example) DO UPDATE SET
                    category=excluded.category,
                    hot_technology=CASE WHEN excluded.hot_technology='Y' OR career_software_skills.hot_technology='Y' THEN 'Y' ELSE 'N' END,
                    in_demand=CASE WHEN excluded.in_demand='Y' OR career_software_skills.in_demand='Y' THEN 'Y' ELSE 'N' END
                ''',
                (occ_map[code], example, cat_name, hot, demand),
            )
            soft_imported += 1

    # 5. Sync individual specialized IT/Tech careers & starter enrichments
    curated_created = sync_curated_careers(c)

    # Remove alternate titles on OTHER careers that exactly duplicate a standalone career's official name
    c.execute('''
        DELETE FROM career_alternate_titles
        WHERE EXISTS (
            SELECT 1 FROM careers ca
            WHERE lower(ca.name) = lower(career_alternate_titles.title)
              AND ca.id != career_alternate_titles.career_id
        )
    ''')

    c.execute(
        'INSERT INTO data_sources(source, version, records) VALUES(?,?,?)',
        ('O*NET Database + Curated Specializations', '31.1', len(occ_map)),
    )
    c.commit()
    total_careers = c.execute('SELECT COUNT(*) FROM careers').fetchone()[0]
    total_alt = c.execute('SELECT COUNT(*) FROM career_alternate_titles').fetchone()[0]
    total_edu = c.execute("SELECT COUNT(*) FROM careers WHERE COALESCE(education_level, '') != ''").fetchone()[0]
    total_resp = c.execute("SELECT COUNT(*) FROM careers WHERE COALESCE(responsibilities, '') != ''").fetchone()[0]
    c.close()

    print(f'Imported/updated {len(occ_map)} O*NET occupations and {curated_created} new curated individual careers (total careers: {total_careers}).')
    print(f'Imported/updated {imported_skills} O*NET occupation-skill ratings (IM >= {args.min_importance}).')
    print(f'Populated responsibilities for {total_resp} careers and education levels for {total_edu} careers.')
    print(f'Processed {alt_imported} alternate title records (unique alternate titles in DB: {total_alt}).')


if __name__ == '__main__':
    main()
