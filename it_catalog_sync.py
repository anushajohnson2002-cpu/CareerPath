"""Restrict CareerPath catalog to IT & IT-related careers across the 8 IT tracks."""

import sys

from curated_careers import sync_curated_careers
from db_compat import get_connection
from import_onet import CATEGORIES, classify_category, ensure_schema

NON_IT_DOMAIN_SKILLS = [
    'Aviation Navigation & Operations',
    'Aircraft Systems & Inspections',
    'Emergency Response Procedures',
    'Communications & Radar Operations',
    'Risk Assessment & Safety Management',
    'Leadership & Tactical Coordination',
    'Clinical Diagnosis & Patient Care',
    'Cardiology & Critical Care',
    'Medical Terminology & Health Informatics',
    'Financial Analysis & Valuation',
    'Regulatory & Legal Compliance',
    'Engineering Design & CAD',
    'Calibration & Instrumentation',
    'Scientific Research & Lab Methods',
    'Psychological & Behavioral Assessment',
    'Curriculum Design & Pedagogy',
    'Visual Arts & Digital Media Production',
    'Culinary Arts & Food Safety',
    'Construction & Structural Operations',
    'Logistics & Fleet Operations',
]

KEEP_ONET_CODES = {
    '11-3021.00',  # Computer and Information Systems Managers
    '15-1211.00',  # Computer Systems Analysts
    '15-1211.01',  # Health Informatics Specialists
    '15-1212.00',  # Information Security Analysts
    '15-1221.00',  # Computer and Information Research Scientists
    '15-1231.00',  # Computer Network Support Specialists
    '15-1232.00',  # Computer User Support Specialists
    '15-1241.00',  # Computer Network Architects
    '15-1241.01',  # Telecommunications Engineering Specialists
    '15-1242.00',  # Database Administrators
    '15-1243.00',  # Database Architects
    '15-1243.01',  # Data Warehousing Specialists
    '15-1244.00',  # Network and Computer Systems Administrators
    '15-1251.00',  # Computer Programmers
    '15-1252.00',  # Software Developers
    '15-1253.00',  # Software Quality Assurance Analysts and Testers
    '15-1254.00',  # Web Developers
    '15-1255.00',  # Web and Digital Interface Designers
    '15-1255.01',  # Video Game Designers
    '15-1299.01',  # Web Administrators
    '15-1299.02',  # Geographic Information Systems Technologists and Technicians
    '15-1299.03',  # Document Management Specialists
    '15-1299.04',  # Penetration Testers
    '15-1299.05',  # Information Security Engineers
    '15-1299.06',  # Digital Forensics Analysts
    '15-1299.07',  # Blockchain Engineers
    '15-1299.08',  # Computer Systems Engineers/Architects
    '15-1299.09',  # Information Technology Project Managers
    '15-2051.00',  # Data Scientists
    '15-2051.01',  # Business Intelligence Analysts
    '15-2051.02',  # Clinical Data Managers
    '15-2099.01',  # Bioinformatics Technicians
    '17-2061.00',  # Computer Hardware Engineers
}


def sync_it_catalog():
    c = get_connection()
    try:
        ensure_schema(c)

        # 1. Sync curated LinkedIn/Naukri/Indeed IT roles first
        created = sync_curated_careers(c)

        # 2. Identify non-IT careers to remove cleanly
        all_careers = c.execute('SELECT id, name, onet_code, source FROM careers').fetchall()
        delete_ids = []
        keep_rows = []
        for row in all_careers:
            code = (row['onet_code'] or '').strip()
            if row['source'] == 'curated' or code in KEEP_ONET_CODES:
                keep_rows.append(row)
            else:
                delete_ids.append(row['id'])

        if delete_ids:
            ph = ','.join(['?'] * len(delete_ids))
            c.execute(f'DELETE FROM career_skills WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM career_alternate_titles WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM career_software_skills WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM student_career WHERE career_id IN ({ph})', delete_ids)
            c.execute(f'DELETE FROM careers WHERE id IN ({ph})', delete_ids)

        # 3. Reclassify kept O*NET IT careers into the 8 IT Career Tracks
        for row in keep_rows:
            if row['source'] != 'curated':
                track = classify_category(row['onet_code'], row['name'])
                c.execute('UPDATE careers SET category=? WHERE id=?', (track, row['id']))

        # 4. Clean out non-IT domain skills if present (keeping pure IT & workplace skills)
        non_it_names = list(NON_IT_DOMAIN_SKILLS)
        if non_it_names:
            sk_rows = c.execute(
                f"SELECT id FROM skills WHERE name IN ({','.join(['?'] * len(non_it_names))})",
                non_it_names,
            ).fetchall()
            sk_ids = [r['id'] for r in sk_rows]
            if sk_ids:
                ph = ','.join(['?'] * len(sk_ids))
                c.execute(f'DELETE FROM career_skills WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM student_skills WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM results WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM questions WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM assessments WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM courses WHERE skill_id IN ({ph})', sk_ids)
                c.execute(f'DELETE FROM skills WHERE id IN ({ph})', sk_ids)

        c.commit()

        # Summary report
        total_c = c.execute('SELECT COUNT(*) FROM careers WHERE COALESCE(is_active,1)=1').fetchone()[0]
        total_s = c.execute('SELECT COUNT(*) FROM skills').fetchone()[0]
        total_q = c.execute('SELECT COUNT(*) FROM questions WHERE COALESCE(is_active,1)=1').fetchone()[0]
        total_alt = c.execute('SELECT COUNT(*) FROM career_alternate_titles').fetchone()[0]
        print(f'Added new curated IT careers: {created}')
        print(f'Removed non-IT careers: {len(delete_ids)}')
        print(f'Active IT careers remaining: {total_c}')
        print(f'Active IT alt job titles: {total_alt}')
        print(f'Active skills: {total_s}, Active questions: {total_q}')
        for cat in CATEGORIES:
            cnt = c.execute('SELECT COUNT(*) FROM careers WHERE category=? AND COALESCE(is_active,1)=1', (cat,)).fetchone()[0]
            print(f'  - {cat}: {cnt}')
    finally:
        c.close()


if __name__ == '__main__':
    sync_it_catalog()
