import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as cp_app
import email_verify


class _ConnProxy:
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        return self._conn.execute(sql, params)

    def commit(self):
        return self._conn.commit()

    def close(self):
        return None


class EmailVerificationTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / 'test_verify.db'
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript('''
            CREATE TABLE users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT UNIQUE,
                password TEXT,
                role TEXT,
                is_verified INTEGER DEFAULT 1,
                verify_code TEXT DEFAULT '',
                verify_expires TEXT DEFAULT '',
                require_login_otp INTEGER DEFAULT 0
            );
        ''')
        self.conn.commit()
        cp_app.app.config['TESTING'] = True
        self.client = cp_app.app.test_client()

    def tearDown(self):
        self.conn.close()
        self.tmpdir.cleanup()

    def test_otp_generation_expiry_and_exemptions(self):
        code = email_verify.generate_otp()
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())
        self.assertFalse(email_verify.is_otp_expired(email_verify.otp_expiry_iso(10)))
        self.assertTrue(email_verify.is_otp_expired(email_verify.otp_expiry_iso(-1)))
        self.assertTrue(email_verify.is_verification_exempt('any@example.com', role='admin'))
        self.assertTrue(email_verify.is_verification_exempt('student@careerpath.local', role='student'))
        with patch.dict(os.environ, {'VERIFICATION_EXEMPT_EMAILS': 'vip@test.edu, demo@test.edu'}):
            self.assertTrue(email_verify.is_verification_exempt('VIP@test.edu', role='student'))
            self.assertFalse(email_verify.is_verification_exempt('other@test.edu', role='student'))

    def test_exempt_registration_skips_verification(self):
        with patch.object(cp_app, 'db', side_effect=lambda: _ConnProxy(self.conn)), \
             patch.dict(os.environ, {'VERIFICATION_EXEMPT_EMAILS': 'exempt@example.com'}):
            resp = self.client.post('/register', data={
                'name': 'Exempt User',
                'email': 'exempt@example.com',
                'password': 'password123',
                'confirm_password': 'password123',
            }, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/student-login', resp.headers['Location'])
        row = self.conn.execute('SELECT is_verified FROM users WHERE email=?', ('exempt@example.com',)).fetchone()
        self.assertEqual(row['is_verified'], 1)

    def test_standard_registration_requires_otp_before_login(self):
        sent_codes = []

        def fake_send(to_email, name, code):
            sent_codes.append((to_email, code))
            return True, 'sent'

        with patch.object(cp_app, 'db', side_effect=lambda: _ConnProxy(self.conn)), \
             patch.object(cp_app, 'send_verification_email', side_effect=fake_send):
            reg_resp = self.client.post('/register', data={
                'name': 'New Student',
                'email': 'newuser@example.com',
                'password': 'password123',
                'confirm_password': 'password123',
            }, follow_redirects=False)
            self.assertEqual(reg_resp.status_code, 302)
            self.assertIn('/verify-email', reg_resp.headers['Location'])
            self.assertEqual(len(sent_codes), 1)
            code = sent_codes[0][1]

            # Wrong code rejected
            bad_verify = self.client.post('/verify-email', data={
                'email': 'newuser@example.com',
                'code': '000000' if code != '000000' else '111111',
            }, follow_redirects=False)
            self.assertEqual(bad_verify.status_code, 200)
            row = self.conn.execute('SELECT is_verified FROM users WHERE email=?', ('newuser@example.com',)).fetchone()
            self.assertEqual(row['is_verified'], 0)

            # Valid code verifies account on sign-up
            ok_verify = self.client.post('/verify-email', data={
                'email': 'newuser@example.com',
                'code': code,
            }, follow_redirects=False)
            self.assertEqual(ok_verify.status_code, 302)
            self.assertIn('/student-login', ok_verify.headers['Location'])
            row = self.conn.execute('SELECT is_verified FROM users WHERE email=?', ('newuser@example.com',)).fetchone()
            self.assertEqual(row['is_verified'], 1)

            # Resend on already verified account without pending login OTP redirects to login
            resend_resp = self.client.post('/resend-verification', data={
                'email': 'newuser@example.com',
            }, follow_redirects=False)
            self.assertEqual(resend_resp.status_code, 302)
            self.assertIn('/student-login', resend_resp.headers['Location'])

            # Subsequent login also requires a fresh OTP for non-exempt accounts
            login_otp_resp = self.client.post('/student-login', data={
                'email': 'newuser@example.com',
                'password': 'password123',
            }, follow_redirects=False)
            self.assertEqual(login_otp_resp.status_code, 302)
            self.assertIn('/verify-email', login_otp_resp.headers['Location'])
            self.assertEqual(len(sent_codes), 2)
            login_code = sent_codes[1][1]

            ok_login_verify = self.client.post('/verify-email', data={
                'email': 'newuser@example.com',
                'code': login_code,
            }, follow_redirects=False)
            self.assertEqual(ok_login_verify.status_code, 302)
            self.assertIn('/student', ok_login_verify.headers['Location'])

    def test_existing_accounts_skip_except_abhinav(self):
        from werkzeug.security import generate_password_hash
        pw = generate_password_hash('password123')
        self.conn.execute(
            'INSERT INTO users(name,email,password,role,is_verified,require_login_otp) VALUES(?,?,?,?,?,?)',
            ('Legacy', 'legacy@example.com', pw, 'student', 1, 0),
        )
        self.conn.execute(
            'INSERT INTO users(name,email,password,role,is_verified,require_login_otp) VALUES(?,?,?,?,?,?)',
            ('Abhinav', 'abhinavp01777@gmail.com', pw, 'student', 1, 0),
        )
        self.conn.commit()

        sent_codes = []
        with patch.object(cp_app, 'db', side_effect=lambda: _ConnProxy(self.conn)), \
             patch.object(cp_app, 'send_verification_email', side_effect=lambda e, n, c: (sent_codes.append((e, c)) or True, 'sent')):
            legacy_resp = self.client.post('/student-login', data={
                'email': 'legacy@example.com',
                'password': 'password123',
            }, follow_redirects=False)
            self.assertEqual(legacy_resp.status_code, 302)
            self.assertIn('/student', legacy_resp.headers['Location'])
            self.assertEqual(len(sent_codes), 0)

            with self.client.session_transaction() as sess:
                sess.clear()

            abhi_resp = self.client.post('/student-login', data={
                'email': 'abhinavp01777@gmail.com',
                'password': 'password123',
            }, follow_redirects=False)
            self.assertEqual(abhi_resp.status_code, 302)
            self.assertIn('/verify-email', abhi_resp.headers['Location'])
            self.assertEqual(len(sent_codes), 1)
            self.assertEqual(sent_codes[0][0], 'abhinavp01777@gmail.com')
