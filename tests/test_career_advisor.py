import sqlite3
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

from flask import render_template, session

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app as cp_app
import career_advisor


def _make_memory_db():
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.executescript(
        '''
        CREATE TABLE careers (
            id INTEGER PRIMARY KEY,
            name TEXT,
            category TEXT,
            description TEXT,
            education_level TEXT,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE skills (
            id INTEGER PRIMARY KEY,
            name TEXT
        );
        CREATE TABLE career_skills (
            career_id INTEGER,
            skill_id INTEGER,
            importance INTEGER
        );
        INSERT INTO careers VALUES
            (1, 'Backend Developer', 'Technology', 'Build server-side APIs and databases.', 'Bachelor', 1),
            (2, 'Frontend Developer', 'Technology', 'Build responsive web interfaces.', 'Bachelor', 1),
            (3, 'Data Analyst', 'Analytics', 'Analyze business datasets with SQL and Python.', 'Bachelor', 1);
        INSERT INTO skills VALUES
            (1, 'Python'), (2, 'SQL'), (3, 'RESTful APIs'),
            (4, 'HTML'), (5, 'CSS'), (6, 'JavaScript'), (7, 'Excel');
        INSERT INTO career_skills VALUES
            (1, 1, 5), (1, 2, 5), (1, 3, 4),
            (2, 4, 5), (2, 5, 5), (2, 6, 5),
            (3, 1, 4), (3, 2, 5), (3, 7, 4);
        '''
    )
    return conn


class CareerAdvisorTests(unittest.TestCase):
    def test_chat_greeting_prompts_for_skills(self):
        conn = _make_memory_db()
        try:
            out = career_advisor.chat_career_advisor(conn, [{'role': 'user', 'content': 'Hi'}])
            self.assertEqual(out['mode'], 'local')
            self.assertEqual(out['suggestions'], [])
            self.assertIn('skills', out['reply'].lower())
        finally:
            conn.close()

    def test_chat_local_fallback_returns_reply_and_matching_cards(self):
        conn = _make_memory_db()
        try:
            with patch.dict('os.environ', {'GEMINI_API_KEY': '', 'GROQ_API_KEY': ''}):
                out = career_advisor.chat_career_advisor(
                    conn,
                    [{'role': 'user', 'content': 'I know Python, SQL, and RESTful APIs'}],
                )
            self.assertEqual(out['mode'], 'local')
            self.assertGreaterEqual(len(out['suggestions']), 2)
            self.assertEqual(out['suggestions'][0]['name'], 'Backend Developer')
            self.assertIn('Backend Developer', out['reply'])
        finally:
            conn.close()

    def test_grounded_rag_chat_filters_out_hallucinated_ids(self):
        conn = _make_memory_db()
        try:
            fake_llm = {
                'reply': 'Data Analyst is a great fit for your Python and SQL skills.',
                'recommendations': [
                    {'career_id': 9999, 'reason': 'Hallucinated role', 'next_skill': 'Magic'},
                    {'career_id': 3, 'reason': 'Strong Python and SQL fit.', 'next_skill': 'Excel'},
                ],
            }
            with patch.dict('os.environ', {'GEMINI_API_KEY': 'fake-key', 'GROQ_API_KEY': ''}):
                with patch('career_advisor._call_gemini', return_value=fake_llm):
                    out = career_advisor.chat_career_advisor(
                        conn,
                        [{'role': 'user', 'content': 'I know Python and SQL'}],
                    )
            self.assertEqual(out['mode'], 'gemini')
            self.assertIn('Data Analyst', out['reply'])
            self.assertEqual([s['id'] for s in out['suggestions']], [3])
        finally:
            conn.close()

    def test_api_chat_endpoint_validates_and_chatbot_page_renders(self):
        cp_app.app.config['TESTING'] = True
        client = cp_app.app.test_client()
        resp = client.post('/api/career-chat', json={'messages': []})
        self.assertEqual(resp.status_code, 400)

        with cp_app.app.test_request_context('/ai-advisor'):
            session['uid'] = 10
            session['role'] = 'student'
            session['name'] = 'Alex'
            html = render_template(
                'careers/ai_advisor.html',
                selected_careers=[],
                student_skill_names=['Python', 'SQL'],
            )
        self.assertIn('id="cpAiChatbot"', html)
        self.assertIn('id="cpChatThread"', html)
        self.assertIn('id="cpRecentChatsList"', html)
        self.assertIn('cp-pi-shell', html)
        self.assertIn('cp-pi-rail', html)
        self.assertIn('modelSelectable: false', html)
        self.assertIn('id="cpPromptBar"', html)
        self.assertIn('static/css/prompt-bar.css', html)
        self.assertIn('static/js/prompt-bar.js', html)
        self.assertIn("defaultEffort: 'Max'", html)
        self.assertIn('Your Saved Skills', html)

    def test_general_question_with_empty_recommendations_keeps_empty_cards(self):
        conn = _make_memory_db()
        try:
            fake_llm = {
                'reply': 'A REST API uses HTTP methods like GET, POST, PUT, and DELETE.',
                'recommendations': [],
            }
            with patch.dict('os.environ', {'GEMINI_API_KEY': '', 'GROQ_API_KEY': 'fake-groq'}):
                with patch('career_advisor._call_groq', return_value=fake_llm):
                    out = career_advisor.chat_career_advisor(
                        conn,
                        [{'role': 'user', 'content': 'What is a REST API?'}],
                    )
            self.assertEqual(out['mode'], 'groq')
            self.assertIn('REST API', out['reply'])
            self.assertEqual(out['suggestions'], [])
        finally:
            conn.close()

    def test_interview_question_does_not_force_career_cards_in_local_mode(self):
        conn = _make_memory_db()
        try:
            with patch.dict('os.environ', {'GEMINI_API_KEY': '', 'GROQ_API_KEY': ''}):
                out = career_advisor.chat_career_advisor(
                    conn,
                    [{'role': 'user', 'content': 'how to prepare for an interview for backend developer'}],
                )
            self.assertEqual(out['suggestions'], [])
            self.assertIn('interview', out['reply'].lower())
        finally:
            conn.close()

    def test_multiturn_topic_switch_updates_recommendations(self):
        conn = _make_memory_db()
        try:
            with patch.dict('os.environ', {'GEMINI_API_KEY': '', 'GROQ_API_KEY': ''}):
                out = career_advisor.chat_career_advisor(
                    conn,
                    [
                        {'role': 'user', 'content': 'I know Python and SQL'},
                        {'role': 'assistant', 'content': 'Backend Developer fits well.'},
                        {'role': 'user', 'content': 'What about HTML, CSS, JavaScript?'},
                    ],
                )
            self.assertEqual(out['suggestions'][0]['name'], 'Frontend Developer')
        finally:
            conn.close()
