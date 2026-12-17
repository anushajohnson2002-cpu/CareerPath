from db_compat import CompatRow, translate_sql


def test_translate_sql_placeholders_and_quotes():
    sql = "SELECT * FROM questions WHERE skill_id=? AND question != 'What?' AND id=?"
    assert translate_sql(sql) == "SELECT * FROM questions WHERE skill_id=%s AND question != 'What?' AND id=%s"


def test_translate_sql_insert_or_ignore():
    sql = "INSERT OR IGNORE INTO skills(name) VALUES(?)"
    assert translate_sql(sql) == "INSERT INTO skills(name) VALUES(%s) ON CONFLICT DO NOTHING"


def test_compat_row_supports_key_and_positional_access():
    row = CompatRow({'id': 42, 'name': 'Python'})
    assert row['id'] == 42
    assert row['name'] == 'Python'
    assert row[0] == 42
    assert row[1] == 'Python'
    assert dict(row) == {'id': 42, 'name': 'Python'}
