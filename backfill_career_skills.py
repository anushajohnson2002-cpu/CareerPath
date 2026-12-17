"""Backfill career_skills for any career that currently has 0 associated skills."""

import sys

from db_compat import get_connection


def backfill_missing_career_skills(c, target_count: int = 8) -> int:
    """Assign top category-matching skills to every career with zero career_skills rows."""
    empty_careers = c.execute('''
        SELECT ca.id, ca.name, COALESCE(NULLIF(TRIM(ca.category), ''), 'Other professional and technical occupations') AS category
        FROM careers ca
        LEFT JOIN career_skills cs ON cs.career_id = ca.id
        GROUP BY ca.id, ca.name, ca.category
        HAVING COUNT(cs.skill_id) = 0
        ORDER BY ca.id
    ''').fetchall()

    if not empty_careers:
        return 0

    global_top = c.execute('''
        SELECT cs.skill_id,
               ROUND(AVG(COALESCE(cs.required, 3)))::INTEGER AS req_lvl,
               COUNT(*) AS freq
        FROM career_skills cs
        WHERE EXISTS (
            SELECT 1 FROM questions q WHERE q.skill_id = cs.skill_id AND COALESCE(q.is_active, 1) = 1
        )
        GROUP BY cs.skill_id
        ORDER BY freq DESC, cs.skill_id
        LIMIT ?
    ''', (target_count,)).fetchall()

    category_cache = {}
    rows_to_insert = []
    for career in empty_careers:
        cat = career['category']
        if cat not in category_cache:
            cat_skills = c.execute('''
                SELECT cs.skill_id,
                       ROUND(AVG(COALESCE(cs.required, 3)))::INTEGER AS req_lvl,
                       COUNT(*) AS freq
                FROM career_skills cs
                JOIN careers ca ON ca.id = cs.career_id
                WHERE ca.category = ?
                  AND EXISTS (
                      SELECT 1 FROM questions q WHERE q.skill_id = cs.skill_id AND COALESCE(q.is_active, 1) = 1
                  )
                GROUP BY cs.skill_id
                ORDER BY freq DESC, cs.skill_id
                LIMIT ?
            ''', (cat, target_count)).fetchall()
            category_cache[cat] = cat_skills or global_top

        chosen = category_cache[cat]
        for idx, sk in enumerate(chosen):
            req = max(1, min(5, int(sk['req_lvl'] or 3)))
            prio = 'High' if idx < 3 else ('Medium' if idx < 6 else 'Low')
            rows_to_insert.append((career['id'], sk['skill_id'], req, prio, 'category_backfill'))

    for start in range(0, len(rows_to_insert), 500):
        chunk = rows_to_insert[start:start + 500]
        values_sql = ', '.join(['(?,?,?,?,?)'] * len(chunk))
        flat_params = [val for row in chunk for val in row]
        c.execute(
            f'INSERT INTO career_skills(career_id, skill_id, required, priority, source) VALUES {values_sql} ON CONFLICT DO NOTHING',
            flat_params,
        )

    return len(rows_to_insert)


if __name__ == '__main__':
    conn = get_connection()
    try:
        added = backfill_missing_career_skills(conn)
        conn.commit()
        remaining = conn.execute('''
            SELECT COUNT(*) FROM (
                SELECT ca.id
                FROM careers ca
                LEFT JOIN career_skills cs ON cs.career_id = ca.id
                GROUP BY ca.id
                HAVING COUNT(cs.skill_id) = 0
            ) t
        ''').fetchone()[0]
        print(f'Inserted {added} career_skills rows. Careers with 0 skills remaining: {remaining}')
    except Exception as exc:
        conn.rollback()
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()
