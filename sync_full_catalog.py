"""Synchronize CareerPath PostgreSQL catalog with curated A-R IT & Corporate careers plus matching O*NET 31.1 corporate/IT roles."""

from collections import defaultdict
from pathlib import Path
import re
import sys

from curated_careers import CURATED_CAREERS
from data.question_bank.batch_07_corporate_skills import QUESTIONS as CORP_SKILL_QUESTIONS
from db_compat import get_connection
from import_onet import (
    CATEGORIES,
    EDUCATION_CATEGORY_LABELS,
    classify_category,
    ensure_schema,
    get,
    norm,
    read_rows,
)
from seed_question_bank import seed_question_bank

ROOT = Path(__file__).resolve().parent
ONET_DIR = ROOT / 'data' / 'onet'

# Explicit O*NET-to-curated alias pairs so near-duplicates merge into one clean career record
ONET_TO_CURATED_ALIAS = {
    '15-1252.00': 'Software Developer',
    '15-1254.00': 'Web Developer',
    '15-2051.00': 'Data Scientist',
    '15-2051.01': 'Business Intelligence Analyst',
    '15-1299.04': 'Penetration Tester',
    '15-1242.00': 'Database Administrator',
    '15-1243.00': 'Database Architect',
    '15-1212.00': 'Information Security Analyst',
    '15-1299.05': 'Security Engineer',
    '15-1253.00': 'QA Engineer',
    '15-1255.00': 'UI/UX Designer',
    '15-1244.00': 'System Administrator',
    '15-1299.09': 'Project Manager',
    '11-3121.00': 'HR Manager',
    '13-1071.00': 'HR Executive',
    '13-1151.00': 'Training & Development Executive',
    '13-1075.00': 'Employee Relations Specialist',
    '11-3031.00': 'Finance Manager',
    '13-2011.00': 'Accountant',
    '13-2051.00': 'Financial Analyst',
    '13-2054.00': 'Risk Analyst',
    '13-2082.00': 'Tax Consultant',
    '11-2021.00': 'Marketing Manager',
    '13-1161.00': 'Market Research Analyst',
    '11-2022.00': 'Sales Manager',
    '11-3071.04': 'Supply Chain Manager',
    '11-3061.00': 'Purchase Manager',
    '13-1081.02': 'Supply Chain Analyst',
    '13-1041.00': 'Compliance Analyst',
    '13-1041.07': 'Regulatory Affairs Associate',
    '13-1111.00': 'Management Consultant',
    '23-2011.00': 'Legal Assistant',
    '27-1024.00': 'Graphic Designer',
    '27-3042.00': 'Technical Writer',
    '27-4032.00': 'Video Editor',
    '43-4051.00': 'Customer Support Executive',
    '43-9021.00': 'Data Entry Operator',
    '43-3051.00': 'Payroll Executive',
    '43-3061.00': 'Procurement Executive',
    '43-6011.00': 'Executive Assistant',
    '43-9041.00': 'Claims Processing Executive',
    '29-2072.00': 'Medical Coder',
    '43-3021.00': 'Medical Billing Specialist',
}

EXCLUDE_ONET_KEYWORDS = (
    'all other', 'farmer', 'rancher', 'postmaster', 'legislator', 'judge', 'bailiff',
    'court reporter', 'arbitrator', 'clergy', 'funeral', 'mortician', 'athletic',
    'dancer', 'musician', 'actor', 'choreographer', 'model', 'floral', 'craft artist',
    'fine artist', 'potter', 'glass', 'usher', 'counter and rental', 'cashier', 'teller',
    'postal', 'mail carrier', 'meter reader', 'cargo', 'courier', 'dispatcher', 'hotel',
    'travel', 'telemarketer', 'door-to-door', 'street vendor', 'real estate',
    'parts salesperson', 'retail salesperson', 'shipping, receiving', 'coroner', 'poet',
    'biofuels', 'biomass', 'geothermal', 'hydroelectric', 'wind energy', 'brownfield',
    'fitness', 'spa ', 'solar sales', 'appraiser', 'taxiderm', 'gaming', 'gambling',
    'food service', 'lodging', 'construction', 'property', 'natural sciences', 'education',
    'medical and health services', 'industrial production', 'architectural', 'entertainment',
    'camera', 'broadcast', 'sound', 'lighting', 'coach', 'umpire', 'news', 'music',
    'set and exhibit', 'merchandise displayer', 'interior', 'fashion', 'photographer',
    'eligibility interviewer', 'meter', 'correspondence', 'loan interviewer', 'new accounts',
    'machine operator', 'billing and posting', 'office clerks, general',
)


def is_corporate_or_it_onet(code: str, title: str) -> bool:
    tl = title.lower()
    major = code[:2]
    if any(k in tl for k in EXCLUDE_ONET_KEYWORDS):
        return False
    if code in ONET_TO_CURATED_ALIAS:
        return True
    if major == '15':
        return True
    if major in ('11', '13'):
        return True
    if major == '23':
        return 'lawyers' in tl or 'paralegal' in tl
    if major == '27':
        return any(k in tl for k in ('art director', 'special effects', 'graphic', 'editor', 'technical writer', 'public relations', 'writer'))
    if major == '41':
        return any(k in tl for k in ('sales manager', 'sales engineer', 'wholesale', 'advertising sales', 'supervisor'))
    if major == '43':
        return any(k in tl for k in ('bookkeep', 'payroll', 'procurement', 'human resources', 'customer service', 'executive', 'order clerk', 'brokerage', 'credit authorizer', 'supervisor'))
    return code in ('17-2061.00', '29-9021.00')


def sync_full_catalog():
    c = get_connection()
    try:
        ensure_schema(c)
        # 1. Insert 18 corporate/tech domain skills
        for sname in CORP_SKILL_QUESTIONS:
            c.execute('INSERT OR IGNORE INTO skills(name) VALUES(?)', (sname,))
        c.commit()
    finally:
        c.close()

    # 2. Ensure all 154 skills have complete 15-MCQ question banks
    seed_question_bank()

    # 3. Load O*NET CSV metadata for IT & Corporate SOC roles
    occupations = read_rows(ONET_DIR / 'occupation_data.csv')
    kept_onet = {}
    for row in occupations:
        code = get(row, 'O*NET-SOC Code')
        title = get(row, 'Title')
        desc = get(row, 'Description')
        if code and title and is_corporate_or_it_onet(code, title):
            kept_onet[code] = {'code': code, 'title': title, 'desc': desc}

    tasks_by_code = defaultdict(list)
    for row in read_rows(ONET_DIR / 'task_statements.csv'):
        code = get(row, 'O*NET-SOC Code')
        if code in kept_onet:
            task_txt = get(row, 'Task')
            ttype = get(row, 'Task Type')
            if task_txt:
                tasks_by_code[code].append((0 if ttype == 'Core' else 1, task_txt))

    edu_dist = defaultdict(lambda: defaultdict(float))
    for row in read_rows(ONET_DIR / 'education.csv'):
        code = get(row, 'O*NET-SOC Code')
        if code not in kept_onet:
            continue
        if get(row, 'Element ID') != '2.D.1' or get(row, 'Scale ID').upper() != 'RL' or get(row, 'Recommend Suppress') == 'Y':
            continue
        label = EDUCATION_CATEGORY_LABELS.get(get(row, 'Category'))
        raw_val = get(row, 'Data Value')
        if label and raw_val:
            try:
                edu_dist[code][label] += float(raw_val)
            except ValueError:
                pass
    edu_by_code = {
        code: max(dist.items(), key=lambda kv: kv[1])[0]
        for code, dist in edu_dist.items()
        if dist
    }

    alts_by_code = defaultdict(list)
    for fn in ('job_titles.csv', 'sample_of_reported_titles.csv'):
        p = ONET_DIR / fn
        if not p.exists():
            continue
        for row in read_rows(p):
            code = get(row, 'O*NET-SOC Code')
            if code in kept_onet:
                alt = get(row, 'Alternate Title', 'Reported Job Title')
                short = get(row, 'Short Title')
                if alt and len(alts_by_code[code]) < 30:
                    alts_by_code[code].append((alt, short))

    soft_by_code = defaultdict(list)
    for row in read_rows(ONET_DIR / 'software_skills.csv'):
        code = get(row, 'O*NET-SOC Code')
        if code in kept_onet:
            ex = get(row, 'Workplace Example')
            cat = get(row, 'Element Name')
            hot = get(row, 'Hot Technology') or 'N'
            ind = get(row, 'In Demand') or 'N'
            if ex and len(soft_by_code[code]) < 40:
                soft_by_code[code].append((ex, cat, hot, ind))

    onet_skills = defaultdict(lambda: defaultdict(lambda: {'im': None, 'lv': None}))
    for fn in ('essential_skills.csv', 'transferable_skills.csv'):
        for row in read_rows(ONET_DIR / fn):
            code = get(row, 'O*NET-SOC Code')
            if code not in kept_onet or get(row, 'Recommend Suppress') == 'Y' or get(row, 'Not Relevant') == 'Y':
                continue
            sk = get(row, 'Element Name')
            scale = get(row, 'Scale ID').upper()
            raw = get(row, 'Data Value')
            if not sk or not raw:
                continue
            try:
                val = float(raw)
            except ValueError:
                continue
            if scale == 'IM':
                onet_skills[code][sk]['im'] = val
            elif scale == 'LV':
                onet_skills[code][sk]['lv'] = val

    c = get_connection()
    try:
        skill_cache = {r['name']: r['id'] for r in c.execute('SELECT id, name FROM skills').fetchall()}
        curated_names = {item['name'].lower(): item for item in CURATED_CAREERS}
        alias_by_curated_name = defaultdict(list)
        for code, cname in ONET_TO_CURATED_ALIAS.items():
            if code in kept_onet:
                alias_by_curated_name[cname.lower()].append(code)

        kept_career_ids = set()

        # 4A. Upsert all curated IT + Non-IT Corporate careers (A-R) and enrich with linked O*NET metadata
        for item in CURATED_CAREERS:
            name = item['name']
            linked_codes = alias_by_curated_name.get(name.lower(), [])
            primary_code = linked_codes[0] if linked_codes else None
            resp = item['responsibilities']
            edu = item['education_level'] or (edu_by_code.get(primary_code, '') if primary_code else '')

            found = None
            if primary_code:
                found = c.execute('SELECT id FROM careers WHERE onet_code=?', (primary_code,)).fetchone()
            if not found:
                found = c.execute('SELECT id FROM careers WHERE lower(name)=lower(?)', (name,)).fetchone()

            if found:
                cid = found['id']
                c.execute(
                    '''
                    UPDATE careers
                    SET name=?, description=?, onet_code=COALESCE(onet_code, ?),
                        category=?, source='curated', education_level=?, responsibilities=?, is_active=1
                    WHERE id=?
                    ''',
                    (name, item['description'], primary_code, item['category'], edu, resp, cid),
                )
            else:
                cid = c.execute(
                    '''
                    INSERT INTO careers(name, description, onet_code, category, source, education_level, responsibilities, is_active)
                    VALUES(?,?,?,?, 'curated', ?, ?, 1)
                    RETURNING id
                    ''',
                    (name, item['description'], primary_code, item['category'], edu, resp),
                ).fetchone()['id']

            kept_career_ids.add(cid)

            # Sync curated skills (refresh cleanly so every A-R role has its dedicated required skills)
            c.execute("DELETE FROM career_skills WHERE career_id=? AND source IN ('curated', 'domain_mapped', 'category_backfill')", (cid,))
            for sname, req_lv, prio in item['skills']:
                sid = skill_cache[sname]
                c.execute(
                    '''
                    INSERT INTO career_skills(career_id, skill_id, required, priority, importance, onet_level, source)
                    VALUES(?,?,?,?,NULL,NULL,'curated')
                    ON CONFLICT (career_id, skill_id) DO UPDATE SET
                        required=EXCLUDED.required, priority=EXCLUDED.priority, source='curated'
                    ''',
                    (cid, sid, req_lv, prio),
                )

            # Sync curated alternate titles + linked O*NET alternate titles & software tools
            for alt in item.get('alt_titles', []):
                c.execute(
                    'INSERT INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?) ON CONFLICT DO NOTHING',
                    (cid, alt, '', 'curated'),
                )
            for lcode in linked_codes:
                if lcode in kept_onet:
                    c.execute(
                        'INSERT INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?) ON CONFLICT DO NOTHING',
                        (cid, kept_onet[lcode]['title'], '', 'onet_title'),
                    )
                for alt, short in alts_by_code.get(lcode, []):
                    c.execute(
                        'INSERT INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?) ON CONFLICT DO NOTHING',
                        (cid, alt, short, 'onet_job_titles'),
                    )
                for ex, cat, hot, ind in soft_by_code.get(lcode, []):
                    c.execute(
                        'INSERT INTO career_software_skills(career_id, example, category, hot_technology, in_demand) VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING',
                        (cid, ex, cat, hot, ind),
                    )

        # 4B. Upsert remaining distinct O*NET IT & Corporate roles (that don't duplicate curated A-R titles)
        for code, info in kept_onet.items():
            if code in ONET_TO_CURATED_ALIAS:
                continue
            title = info['title']
            # Skip simple plural collision with curated role
            if title.lower() in curated_names or title.rstrip('s').lower() in curated_names:
                continue
            cat = classify_category(code, title)
            tlist = sorted(tasks_by_code.get(code, []), key=lambda z: z[0])
            resp = '\n'.join(t for _, t in tlist[:8])
            edu = edu_by_code.get(code, '')

            found = c.execute('SELECT id FROM careers WHERE onet_code=?', (code,)).fetchone()
            if not found:
                found = c.execute('SELECT id FROM careers WHERE lower(name)=lower(?)', (title,)).fetchone()
            if found:
                cid = found['id']
                c.execute(
                    '''
                    UPDATE careers
                    SET name=?, description=?, onet_code=?, category=?, source='onet',
                        education_level=CASE WHEN ? != '' THEN ? ELSE education_level END,
                        responsibilities=CASE WHEN ? != '' THEN ? ELSE responsibilities END,
                        is_active=1
                    WHERE id=?
                    ''',
                    (title, info['desc'], code, cat, edu, edu, resp, resp, cid),
                )
            else:
                cid = c.execute(
                    '''
                    INSERT INTO careers(name, description, onet_code, category, source, education_level, responsibilities, is_active)
                    VALUES(?,?,?,?,'onet',?,?,1)
                    RETURNING id
                    ''',
                    (title, info['desc'], code, cat, edu, resp),
                ).fetchone()['id']

            kept_career_ids.add(cid)

            # Ensure O*NET skills are present
            for sname, m in onet_skills.get(code, {}).items():
                if m['im'] is None or m['im'] < 2.5 or sname not in skill_cache:
                    continue
                req = max(1, min(5, int(round(m['im']))))
                prio = 'High' if req >= 4 else ('Medium' if req >= 3 else 'Low')
                c.execute(
                    '''
                    INSERT INTO career_skills(career_id, skill_id, required, priority, importance, onet_level, source)
                    VALUES(?,?,?,?,?,?, 'onet')
                    ON CONFLICT (career_id, skill_id) DO NOTHING
                    ''',
                    (cid, skill_cache[sname], req, prio, m['im'], m['lv']),
                )
            for alt, short in alts_by_code.get(code, []):
                c.execute(
                    'INSERT INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?) ON CONFLICT DO NOTHING',
                    (cid, alt, short, 'onet_job_titles'),
                )
            for ex, cat_s, hot, ind in soft_by_code.get(code, []):
                c.execute(
                    'INSERT INTO career_software_skills(career_id, example, category, hot_technology, in_demand) VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING',
                    (cid, ex, cat_s, hot, ind),
                )

        # 5. Remove non-corporate/stale careers cleanly
        all_ids = {r['id'] for r in c.execute('SELECT id FROM careers').fetchall()}
        delete_ids = list(all_ids - kept_career_ids)
        if delete_ids:
            ph = ','.join(['?'] * len(delete_ids))
            c.execute(f'DELETE FROM career_skills WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM career_alternate_titles WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM career_software_skills WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM student_career WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM careers WHERE id IN ({ph})', delete_ids)

        # Reset sequences safely
        for tbl in ('careers', 'skills', 'questions', 'assessments', 'career_alternate_titles', 'career_software_skills', 'student_career'):
            c.execute(
                f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM \"{tbl}\"), 1), (SELECT COUNT(*) > 0 FROM \"{tbl}\"))"
            )

        c.commit()

        total_c = c.execute('SELECT COUNT(*) FROM careers WHERE COALESCE(is_active,1)=1').fetchone()[0]
        total_cur = c.execute("SELECT COUNT(*) FROM careers WHERE source='curated' AND COALESCE(is_active,1)=1").fetchone()[0]
        total_onet = c.execute("SELECT COUNT(*) FROM careers WHERE source='onet' AND COALESCE(is_active,1)=1").fetchone()[0]
        total_s = c.execute('SELECT COUNT(*) FROM skills').fetchone()[0]
        total_q = c.execute('SELECT COUNT(*) FROM questions WHERE COALESCE(is_active,1)=1').fetchone()[0]
        total_alt = c.execute('SELECT COUNT(*) FROM career_alternate_titles').fetchone()[0]
        zero_skills = c.execute('''
            SELECT COUNT(*) FROM (
                SELECT ca.id FROM careers ca LEFT JOIN career_skills cs ON cs.career_id=ca.id
                GROUP BY ca.id HAVING COUNT(cs.skill_id) = 0
            ) t
        ''').fetchone()[0]

        print(f'Removed non-corporate/duplicate careers: {len(delete_ids)}')
        print(f'Total Active Careers: {total_c} (curated={total_cur}, onet_corporate_it={total_onet})')
        print(f'Alternate job titles: {total_alt}')
        print(f'Total Skills: {total_s}, Total Active Questions: {total_q}, Careers with 0 skills: {zero_skills}')
        for cat in CATEGORIES:
            cnt = c.execute('SELECT COUNT(*) FROM careers WHERE category=? AND COALESCE(is_active,1)=1', (cat,)).fetchone()[0]
            print(f'  - {cat}: {cnt}')
    finally:
        c.close()


if __name__ == '__main__':
    sync_full_catalog()
