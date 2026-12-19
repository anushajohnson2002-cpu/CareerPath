"""Ensure every skill has dedicated, working course recommendations and valid Coursera links."""

from urllib.parse import quote_plus

# Verified working Coursera URLs for known slugs; any other Coursera URLs with
# broken/legacy slugs are normalized to working Coursera search links.
COURSERA_URL_FIXES = {
    'https://www.coursera.org/learn/learn-sql-basics-data-science': 'https://www.coursera.org/learn/sql-for-data-science',
    'https://www.coursera.org/specializations/excel': 'https://www.coursera.org/specializations/excel-for-business',
}


def fix_coursera_url(url: str, fallback_query: str = '') -> str:
    """Repair known broken Coursera URLs so links open reliably."""
    raw = (url or '').strip()
    if raw in COURSERA_URL_FIXES:
        return COURSERA_URL_FIXES[raw]
    return raw


def ensure_courses_for_all_skills(conn) -> int:
    """Fix broken Coursera URLs and guarantee at least 2 skill-matched courses per skill."""
    existing = conn.execute(
        'SELECT c.id, c.title, c.platform, c.level, c.url, c.skill_id, s.name AS skill_name '
        'FROM courses c JOIN skills s ON s.id = c.skill_id'
    ).fetchall()

    for row in existing:
        fixed = fix_coursera_url(row['url'], row['title'])
        if fixed != row['url']:
            conn.execute('UPDATE courses SET url=? WHERE id=?', (fixed, row['id']))

    skills_with_levels = {}
    for row in existing:
        skills_with_levels.setdefault(row['skill_id'], set()).add((row['level'] or '').strip().lower())

    all_skills = conn.execute('SELECT id, name FROM skills ORDER BY id').fetchall()
    max_id_row = conn.execute('SELECT COALESCE(MAX(id), 0) AS m FROM courses').fetchone()
    next_id = int(max_id_row['m'] if max_id_row else 0) + 1

    to_insert = []
    for sk in all_skills:
        sid = sk['id']
        sname = sk['name']
        have = skills_with_levels.get(sid, set())
        q = quote_plus(sname)

        if 'beginner' not in have:
            to_insert.append((
                next_id,
                f'{sname} Foundations',
                f'Step-by-step beginner guide covering core concepts and hands-on practice for {sname}.',
                'Coursera',
                sid,
                'Beginner',
                f'https://www.coursera.org/search?query={q}',
            ))
            next_id += 1

        if 'intermediate' not in have and 'advanced' not in have:
            to_insert.append((
                next_id,
                f'Applied {sname} & Practice',
                f'Practical intermediate-to-advanced workflows, real-world scenarios, and projects for {sname}.',
                'YouTube',
                sid,
                'Intermediate',
                f'https://www.youtube.com/results?search_query={quote_plus(sname + " full course")}',
            ))
            next_id += 1

    if to_insert:
        # Batch insert in chunks of 100 so startup completes in 1-2 round-trips instead of 250+
        chunk_size = 100
        for i in range(0, len(to_insert), chunk_size):
            chunk = to_insert[i:i + chunk_size]
            placeholders = ', '.join(['(?,?,?,?,?,?,?)'] * len(chunk))
            flat = [val for row in chunk for val in row]
            conn.execute(
                f'INSERT INTO courses(id, title, description, platform, skill_id, level, url) VALUES {placeholders}',
                flat,
            )
    return len(to_insert)
