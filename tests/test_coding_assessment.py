import unittest
from pathlib import Path
import sys

from flask import render_template, session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app
from coding_challenges import get_coding_challenges_for_skill, is_coding_skill


class CodingChallengeBankTests(unittest.TestCase):
    def test_coding_skills_return_challenges_with_required_fields(self):
        for skill_name, expected_lang in (
            ('Python', 'python'),
            ('JavaScript', 'javascript'),
            ('SQL', 'sql'),
            ('HTML', 'html'),
            ('Programming Fundamentals', 'python'),
        ):
            self.assertTrue(is_coding_skill(skill_name), msg=skill_name)
            challenges = get_coding_challenges_for_skill(skill_name)
            self.assertGreaterEqual(len(challenges), 1)
            self.assertEqual(challenges[0]['language'], expected_lang)
            for ch in challenges:
                self.assertIn('id', ch)
                self.assertIn('starter_code', ch)
                self.assertIn('test_cases', ch)
                self.assertGreaterEqual(len(ch['test_cases']), 1)

    def test_non_coding_skills_return_empty(self):
        for skill_name in ('Critical Thinking', 'Active Listening', 'Management of Personnel Resources'):
            self.assertFalse(is_coding_skill(skill_name))
            self.assertEqual(get_coding_challenges_for_skill(skill_name), [])


class CodingAssessmentTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cp_app.app.config['TESTING'] = True

    def test_assess_template_marks_coding_skills(self):
        skills = [
            {'id': 1, 'name': 'Python'},
            {'id': 2, 'name': 'Critical Thinking'},
        ]
        with cp_app.app.test_request_context('/assess'):
            session['uid'] = 10
            session['role'] = 'student'
            html = render_template(
                'student/assess.html',
                ca=None,
                career_skill_ids=set(),
                skills=skills,
                q_counts={1: 8, 2: 10},
                diff_counts={},
                assessments_map={},
                latest_map={},
                coding_skills={1},
            )
        self.assertIn('Coding Lab', html)
        self.assertIn('bi-code-square', html)
        self.assertIn('bi-journal-check', html)

    def test_test_template_renders_coding_window_and_output_console(self):
        challenges = get_coding_challenges_for_skill('Python')
        qs = [
            {
                'id': 501,
                'difficulty_level': 'Beginner',
                'topic': 'Syntax',
                'question': 'Which keyword defines a function in Python?',
                'a': 'func',
                'b': 'def',
                'c': 'fn',
                'd': 'lambda',
            }
        ]
        with cp_app.app.test_request_context('/test/1'):
            session['uid'] = 10
            session['role'] = 'student'
            html = render_template(
                'student/test.html',
                skill={'id': 1, 'name': 'Python'},
                assessment={'title': 'Python Assessment', 'description': 'Test your Python skills.'},
                qs=qs,
                coding_challenges=challenges,
                ca=None,
            )
        self.assertIn('static/css/coding-lab.css', html)
        self.assertIn('static/js/coding-sandbox.js', html)
        self.assertIn('cp-code-lab', html)
        self.assertIn('cp-code-textarea', html)
        self.assertIn('cp-code-console', html)
        self.assertIn('Run Code', html)
        self.assertIn(f'coding_ran_{challenges[0]["id"]}', html)

    def test_test_template_omits_coding_assets_for_mcq_only_skill(self):
        qs = [
            {
                'id': 601,
                'difficulty_level': 'Beginner',
                'topic': 'Logic',
                'question': 'Sample MCQ?',
                'a': 'A',
                'b': 'B',
                'c': 'C',
                'd': 'D',
            }
        ]
        with cp_app.app.test_request_context('/test/2'):
            session['uid'] = 10
            session['role'] = 'student'
            html = render_template(
                'student/test.html',
                skill={'id': 2, 'name': 'Critical Thinking'},
                assessment=None,
                qs=qs,
                coding_challenges=[],
                ca=None,
            )
        self.assertNotIn('coding-lab.css', html)
        self.assertNotIn('coding-sandbox.js', html)
        self.assertNotIn('cp-code-lab', html)
