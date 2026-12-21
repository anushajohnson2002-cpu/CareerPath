import sqlite3
import unittest
from pathlib import Path
import sys

from flask import render_template, session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app
from course_catalog_sync import ensure_courses_for_all_skills, fix_coursera_url


class _CompatSqliteWrapper:
    """Wrap sqlite3 connection so DISTINCT ON in app.py works in offline unit tests."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        translated = sql.replace('SELECT DISTINCT ON (skill_id)', 'SELECT')
        return self._conn.execute(translated, params)

    def commit(self):
        self._conn.commit()


def _make_db():
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.executescript(
        '''
        CREATE TABLE careers (id INTEGER PRIMARY KEY, name TEXT, category TEXT, description TEXT, onet_code TEXT, is_active INTEGER DEFAULT 1);
        CREATE TABLE skills (id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE career_skills (career_id INTEGER, skill_id INTEGER, required INTEGER, priority TEXT, importance REAL, onet_level REAL, source TEXT);
        CREATE TABLE student_career_skills (user_id INTEGER, career_id INTEGER, skill_id INTEGER);
        CREATE TABLE results (id INTEGER PRIMARY KEY, user_id INTEGER, skill_id INTEGER, level INTEGER, score REAL);
        CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, description TEXT, platform TEXT, skill_id INTEGER, level TEXT, url TEXT);
        CREATE TABLE progress (user_id INTEGER, course_id INTEGER, status TEXT, updated TEXT);

        INSERT INTO careers VALUES (1, 'Data Analyst', 'Analytics', 'Analyze data.', NULL, 1);
        INSERT INTO skills VALUES (1, 'Python'), (2, 'SQL'), (3, 'Quality Control Analysis');
        INSERT INTO career_skills VALUES
            (1, 1, 3, 'High', 4.5, 4.0, 'curated'),
            (1, 2, 4, 'High', 4.5, 4.0, 'curated'),
            (1, 3, 4, 'Medium', 3.5, 3.5, 'curated');
        INSERT INTO courses VALUES
            (1, 'Python for Everybody', 'Learn Python', 'Coursera', 1, 'Beginner', 'https://www.coursera.org/specializations/python'),
            (3, 'SQL for Data Science', 'Learn SQL', 'Coursera', 2, 'Beginner', 'https://www.coursera.org/learn/learn-sql-basics-data-science');
        '''
    )
    return _CompatSqliteWrapper(conn), conn


class RoadmapAndGapsTests(unittest.TestCase):
    def test_completing_course_removes_missing_status_and_updates_readiness(self):
        c, raw = _make_db()
        try:
            # Before completing Python course: all 3 skills Missing -> 0% readiness
            rows_before, counts_before = cp_app.compute_skill_gaps(c, 10, 1)
            self.assertEqual(counts_before['missing'], 3)
            self.assertEqual(counts_before['met'], 0)

            # Complete Python Beginner course (course_id=1 -> level 3 >= required 3)
            raw.execute("INSERT INTO progress VALUES (10, 1, 'Completed', '2026-12-19')")
            rows_after, counts_after = cp_app.compute_skill_gaps(c, 10, 1)
            py_row = next(r for r in rows_after if r['name'] == 'Python')
            self.assertEqual(py_row['status'], 'Met')
            self.assertEqual(counts_after['met'], 1)
            self.assertEqual(counts_after['missing'], 2)
        finally:
            raw.close()

    def test_assessments_complete_gate_blocks_until_all_selected_skills_assessed(self):
        c, raw = _make_db()
        try:
            # No skills selected -> roadmap accessible without assessment
            self.assertTrue(cp_app._assessments_complete_for_career(c, 10, 1))
            raw.execute('INSERT INTO student_career_skills VALUES (10, 1, 1), (10, 1, 2)')
            # Selected but not assessed -> locked
            self.assertFalse(cp_app._assessments_complete_for_career(c, 10, 1))
            raw.execute('INSERT INTO results VALUES (1, 10, 1, 4, 80.0)')
            # Only 1 of 2 assessed -> still locked
            self.assertFalse(cp_app._assessments_complete_for_career(c, 10, 1))
            raw.execute('INSERT INTO results VALUES (2, 10, 2, 4, 80.0)')
            # Both assessed -> unlocked
            self.assertTrue(cp_app._assessments_complete_for_career(c, 10, 1))
        finally:
            raw.close()

    def test_ensure_courses_for_all_skills_and_fixes_coursera_urls(self):
        c, raw = _make_db()
        try:
            inserted = ensure_courses_for_all_skills(c)
            self.assertGreater(inserted, 0)
            # Every skill now has at least 2 courses
            for sk_id in (1, 2, 3):
                cnt = raw.execute('SELECT COUNT(*) FROM courses WHERE skill_id=?', (sk_id,)).fetchone()[0]
                self.assertGreaterEqual(cnt, 2)
            # Broken Coursera URL was repaired
            sql_url = raw.execute('SELECT url FROM courses WHERE id=3').fetchone()[0]
            self.assertEqual(sql_url, 'https://www.coursera.org/learn/sql-for-data-science')
            self.assertEqual(
                fix_coursera_url('https://www.coursera.org/specializations/excel'),
                'https://www.coursera.org/specializations/excel-for-business',
            )
        finally:
            raw.close()

    def test_templates_hide_courses_when_locked_and_align_roadmap_pills(self):
        cp_app.app.config['TESTING'] = True
        ca = {'id': 1, 'name': 'Data Analyst', 'category': 'Analytics', 'onet_code': None}
        with cp_app.app.test_request_context('/student/career/1'):
            session['uid'] = 10
            session['role'] = 'student'
            ws_html = render_template(
                'student/career_workspace.html',
                name='Alex',
                ca=ca,
                selected_careers=[ca],
                sk=[],
                rs=[],
                pending_skills=[],
                assessments_complete=False,
                req_skill_ids=set(),
                req_count=0,
                gap_rows=[],
                gap_counts={'met': 0, 'weak': 0, 'missing': 0, 'pending': 0},
                readiness_pct=0,
                tracked_courses=[],
                preview_courses=[],
                progress_summary={'total': 0, 'completed': 0, 'in_progress': 0},
            )
        self.assertIn('Assessments Required First', ws_html)
        self.assertNotIn('Open Roadmap', ws_html)

        with cp_app.app.test_request_context('/roadmap?career=1'):
            session['uid'] = 10
            session['role'] = 'student'
            rm_html = render_template(
                'student/roadmap.html',
                ca=ca,
                selected_careers=[ca],
                recs=[{
                    'id': 1,
                    'title': 'Quality Control Foundations',
                    'description': 'Learn QC.',
                    'platform': 'Coursera',
                    'level': 'Beginner',
                    'url': 'https://www.coursera.org/search?query=Quality+Control+Analysis',
                    'skill': 'Quality Control Analysis',
                    'score': 1.0,
                    'status': 'Completed',
                    'step_num': 1,
                    'unlocked': True,
                }],
            )
        self.assertIn('cp-road-skill-pill', rm_html)
        self.assertIn('css/roadmap.css', rm_html)
        roadmap_css = Path(__file__).resolve().parents[1].joinpath('static', 'css', 'roadmap.css').read_text(encoding='utf-8')
        self.assertIn('min-width: 0;', roadmap_css)
