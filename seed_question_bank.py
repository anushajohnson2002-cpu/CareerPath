"""Seed and validate the SQLite Skill Assessment Question Bank across all skills."""

import importlib
import os
import pkgutil
import sqlite3
import sys

from import_onet import ensure_schema

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'career_learning.db')


def load_batches():
    """Load STARTER_EXPLANATIONS and merged QUESTIONS map from data/question_bank."""
    pkg = importlib.import_module('data.question_bank')
    starter_explanations = {}
    questions_by_skill = {}

    for _, mod_name, is_pkg in sorted(pkgutil.iter_modules(pkg.__path__)):
        if is_pkg or not mod_name.startswith('batch_'):
            continue
        mod = importlib.import_module(f'data.question_bank.{mod_name}')
        if hasattr(mod, 'STARTER_EXPLANATIONS'):
            starter_explanations.update(mod.STARTER_EXPLANATIONS)
        for skill_name, q_list in getattr(mod, 'QUESTIONS', {}).items():
            questions_by_skill.setdefault(skill_name, []).extend(q_list)

    return starter_explanations, questions_by_skill


def seed_question_bank(db_path=DB_PATH):
    """Apply schema upgrades, enrich existing starter rows, seed all questions, and validate."""
    starter_explanations, questions_by_skill = load_batches()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        ensure_schema(conn)

        skills = conn.execute('SELECT id, name FROM skills ORDER BY id').fetchall()
        skill_id_by_name = {row['name']: row['id'] for row in skills}

        missing_from_seed = [row['name'] for row in skills if row['name'] not in questions_by_skill]
        unknown_in_seed = [name for name in questions_by_skill if name not in skill_id_by_name]
        if missing_from_seed or unknown_in_seed:
            raise RuntimeError(
                f'Skill mismatch detected! missing_from_seed={missing_from_seed}, unknown_in_seed={unknown_in_seed}'
            )

        # 1. Preserve existing starter rows and enrich difficulty/topic/explanation
        existing_rows = conn.execute('SELECT id, question, explanation, difficulty_level, topic FROM questions').fetchall()
        updated_existing = 0
        for row in existing_rows:
            meta = starter_explanations.get(row['question'].strip())
            if meta:
                diff, topic, explanation = meta
                conn.execute(
                    '''
                    UPDATE questions
                    SET difficulty_level=?, topic=?, explanation=?, is_active=1
                    WHERE id=?
                    ''',
                    (diff, topic, explanation, row['id']),
                )
                updated_existing += 1

        # 2. Insert curated questions idempotently (unique index protects (skill_id, lower(trim(question))))
        inserted_count = 0
        valid_answers = {'A', 'B', 'C', 'D'}
        valid_diffs = {'Beginner', 'Intermediate', 'Advanced'}
        for skill_name, q_list in questions_by_skill.items():
            sid = skill_id_by_name[skill_name]
            for item in q_list:
                diff, topic, q_text, opt_a, opt_b, opt_c, opt_d, ans, explanation = item
                ans_norm = ans.strip().upper()
                diff_norm = diff.strip()
                if ans_norm not in valid_answers:
                    raise ValueError(f'Invalid answer {ans!r} for skill {skill_name}: {q_text}')
                if diff_norm not in valid_diffs:
                    raise ValueError(f'Invalid difficulty {diff!r} for skill {skill_name}: {q_text}')
                opts = [opt_a.strip(), opt_b.strip(), opt_c.strip(), opt_d.strip()]
                if any(not o for o in opts) or len(set(opts)) != 4:
                    raise ValueError(f'Options must be 4 distinct non-empty choices for {skill_name}: {q_text}')
                if not explanation.strip():
                    raise ValueError(f'Empty explanation for {skill_name}: {q_text}')

                cur = conn.execute(
                    '''
                    INSERT OR IGNORE INTO questions(
                        skill_id, question, a, b, c, d, answer,
                        explanation, difficulty_level, topic, is_active
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    ''',
                    (
                        sid,
                        q_text.strip(),
                        opt_a.strip(),
                        opt_b.strip(),
                        opt_c.strip(),
                        opt_d.strip(),
                        ans_norm,
                        explanation.strip(),
                        diff_norm,
                        topic.strip(),
                    ),
                )
                if cur.rowcount == 1:
                    inserted_count += 1

        # 3. Ensure every skill has an assessment metadata row
        for row in skills:
            conn.execute(
                '''
                INSERT OR IGNORE INTO assessments(skill_id, title, description, is_active)
                VALUES (?, ?, ?, 1)
                ''',
                (
                    row['id'],
                    f"{row['name']} Assessment",
                    f"Evaluate your applied knowledge of {row['name']} across Beginner, Intermediate, and Advanced concepts.",
                ),
            )

        # Backfill assessment_id on any existing results missing it
        conn.execute(
            '''
            UPDATE results
            SET assessment_id = (SELECT a.id FROM assessments a WHERE a.skill_id = results.skill_id LIMIT 1)
            WHERE assessment_id IS NULL
            '''
        )

        conn.commit()

        # 4. Validate completeness & duplicates in SQLite
        validation_errors = []
        for row in skills:
            counts = {
                r['difficulty_level']: r['cnt']
                for r in conn.execute(
                    '''
                    SELECT difficulty_level, COUNT(*) AS cnt
                    FROM questions
                    WHERE skill_id=? AND COALESCE(is_active, 1)=1
                    GROUP BY difficulty_level
                    ''',
                    (row['id'],),
                ).fetchall()
            }
            beg = counts.get('Beginner', 0)
            inter = counts.get('Intermediate', 0)
            adv = counts.get('Advanced', 0)
            if beg < 5 or inter < 5 or adv < 5:
                validation_errors.append(
                    f"{row['name']} (id={row['id']}): Beginner={beg}, Intermediate={inter}, Advanced={adv}"
                )

        if validation_errors:
            raise RuntimeError('Validation failed for skills:\n' + '\n'.join(validation_errors))

        total_active = conn.execute(
            'SELECT COUNT(*) FROM questions WHERE COALESCE(is_active, 1)=1'
        ).fetchone()[0]
        diff_totals = conn.execute(
            '''
            SELECT difficulty_level, COUNT(*) AS cnt
            FROM questions
            WHERE COALESCE(is_active, 1)=1
            GROUP BY difficulty_level
            ORDER BY CASE difficulty_level WHEN 'Beginner' THEN 1 WHEN 'Intermediate' THEN 2 ELSE 3 END
            '''
        ).fetchall()
        assessment_cnt = conn.execute('SELECT COUNT(*) FROM assessments').fetchone()[0]

        print(f'Skills verified: {len(skills)}')
        print(f'Existing starter rows enriched: {updated_existing}')
        print(f'New questions inserted: {inserted_count}')
        print(f'Total active questions in DB: {total_active}')
        for r in diff_totals:
            print(f"  - {r['difficulty_level']}: {r['cnt']}")
        print(f'Total assessment definitions: {assessment_cnt}')
    finally:
        conn.close()


if __name__ == '__main__':
    try:
        seed_question_bank()
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
