"""Interactive coding challenges for technical coding skills in CareerPath."""

CHALLENGES = {
    # --- PYTHON CHALLENGES ---
    'py-sum-evens': {
        'id': 'py-sum-evens',
        'title': 'Sum of Even Numbers',
        'language': 'python',
        'difficulty': 'Beginner',
        'prompt': (
            'Write a function `sum_evens(nums)` that takes a list of integers and returns '
            'the sum of all even numbers in the list. Print a sample call if you like.'
        ),
        'starter_code': (
            'def sum_evens(nums):\n'
            '    # Return the sum of all even integers in nums\n'
            '    pass\n\n'
            'print(sum_evens([1, 2, 3, 4, 5, 6]))\n'
        ),
        'hint': 'Use a loop or sum(n for n in nums if n % 2 == 0).',
        'test_cases': [
            {'label': 'Mixed list [1, 2, 3, 4, 5, 6]', 'expr': 'sum_evens([1, 2, 3, 4, 5, 6])', 'expected': 12},
            {'label': 'All odd [1, 3, 5]', 'expr': 'sum_evens([1, 3, 5])', 'expected': 0},
            {'label': 'Negatives [-4, -3, 2, 0]', 'expr': 'sum_evens([-4, -3, 2, 0])', 'expected': -2},
        ],
    },
    'py-word-freq': {
        'id': 'py-word-freq',
        'title': 'Word Frequency Counter',
        'language': 'python',
        'difficulty': 'Intermediate',
        'prompt': (
            'Write a function `word_counts(text)` that splits `text` by whitespace, '
            'lowercases each word, and returns a dictionary mapping each word to its count.'
        ),
        'starter_code': (
            'def word_counts(text):\n'
            '    # Return a dict of lowercase word -> frequency\n'
            '    pass\n\n'
            'print(word_counts("Data data science"))\n'
        ),
        'hint': 'Split with text.lower().split() and count occurrences in a dict.',
        'test_cases': [
            {'label': '"Data data science"', 'expr': 'word_counts("Data data science")', 'expected': {'data': 2, 'science': 1}},
            {'label': 'Empty string ""', 'expr': 'word_counts("")', 'expected': {}},
            {'label': '"a b a c a"', 'expr': 'word_counts("a b a c a")', 'expected': {'a': 3, 'b': 1, 'c': 1}},
        ],
    },
    'py-two-sum': {
        'id': 'py-two-sum',
        'title': 'Target Pair Indices',
        'language': 'python',
        'difficulty': 'Advanced',
        'prompt': (
            'Write a function `two_sum(nums, target)` that returns a list `[i, j]` of two '
            'distinct indices (`i < j`) whose values add up to `target`, or `[]` if none exists.'
        ),
        'starter_code': (
            'def two_sum(nums, target):\n'
            '    # Return [i, j] where nums[i] + nums[j] == target\n'
            '    pass\n\n'
            'print(two_sum([2, 7, 11, 15], 9))\n'
        ),
        'hint': 'Track previously seen values and their indices in a dictionary.',
        'test_cases': [
            {'label': '[2, 7, 11, 15], target=9', 'expr': 'two_sum([2, 7, 11, 15], 9)', 'expected': [0, 1]},
            {'label': '[3, 2, 4], target=6', 'expr': 'two_sum([3, 2, 4], 6)', 'expected': [1, 2]},
            {'label': '[1, 2, 3], target=10', 'expr': 'two_sum([1, 2, 3], 10)', 'expected': []},
        ],
    },
    'py-oop-bank': {
        'id': 'py-oop-bank',
        'title': 'BankAccount Class',
        'language': 'python',
        'difficulty': 'Intermediate',
        'prompt': (
            'Implement a `BankAccount` class initialized with `balance=0`, plus `deposit(amount)` '
            'and `withdraw(amount)` methods. `withdraw` should return `False` without changing '
            'balance if `amount > self.balance`, otherwise subtract and return `True`.'
        ),
        'starter_code': (
            'class BankAccount:\n'
            '    def __init__(self, balance=0):\n'
            '        self.balance = balance\n\n'
            '    def deposit(self, amount):\n'
            '        pass\n\n'
            '    def withdraw(self, amount):\n'
            '        pass\n\n'
            'acc = BankAccount(100)\n'
            'acc.deposit(50)\n'
            'print(acc.withdraw(120), acc.balance)\n'
        ),
        'hint': 'In withdraw, check if amount <= self.balance before subtracting.',
        'test_cases': [
            {
                'label': 'Deposit 50 then withdraw 120 from 100',
                'expr': '(lambda a: (a.deposit(50), a.withdraw(120), a.balance)[1:])(BankAccount(100))',
                'expected': [True, 30],
            },
            {
                'label': 'Overdraw returns False and keeps balance',
                'expr': '(lambda a: (a.withdraw(80), a.balance))(BankAccount(50))',
                'expected': [False, 50],
            },
        ],
    },

    # --- JAVASCRIPT CHALLENGES ---
    'js-filter-adults': {
        'id': 'js-filter-adults',
        'title': 'Filter & Sort Active Users',
        'language': 'javascript',
        'difficulty': 'Beginner',
        'prompt': (
            'Write a function `getActiveNames(users)` that takes an array of `{ name, active }` '
            'objects and returns an array of names for users where `active === true`.'
        ),
        'starter_code': (
            'function getActiveNames(users) {\n'
            '  // Return array of names where user.active is true\n'
            '}\n\n'
            'console.log(getActiveNames([{ name: "Ada", active: true }, { name: "Bob", active: false }]));\n'
        ),
        'hint': 'Chain users.filter(u => u.active).map(u => u.name).',
        'test_cases': [
            {
                'label': 'Filters active users',
                'expr': 'getActiveNames([{name:"Ada",active:true},{name:"Bob",active:false},{name:"Lin",active:true}])',
                'expected': ['Ada', 'Lin'],
            },
            {
                'label': 'Empty array',
                'expr': 'getActiveNames([])',
                'expected': [],
            },
        ],
    },
    'js-group-by': {
        'id': 'js-group-by',
        'title': 'Group Items by Key',
        'language': 'javascript',
        'difficulty': 'Intermediate',
        'prompt': (
            'Write a function `groupBy(items, key)` that groups an array of objects into an object '
            'keyed by `item[key]`, where each value is an array of matching items.'
        ),
        'starter_code': (
            'function groupBy(items, key) {\n'
            '  // Group objects by item[key]\n'
            '}\n\n'
            'console.log(groupBy([{role:"dev",name:"A"},{role:"qa",name:"B"}], "role"));\n'
        ),
        'hint': 'Use reduce() to accumulate arrays keyed by item[key].',
        'test_cases': [
            {
                'label': 'Groups by role',
                'expr': 'groupBy([{role:"dev",name:"A"},{role:"qa",name:"B"},{role:"dev",name:"C"}], "role")',
                'expected': {
                    'dev': [{'role': 'dev', 'name': 'A'}, {'role': 'dev', 'name': 'C'}],
                    'qa': [{'role': 'qa', 'name': 'B'}],
                },
            },
            {
                'label': 'Empty list returns {}',
                'expr': 'groupBy([], "role")',
                'expected': {},
            },
        ],
    },

    # --- SQL CHALLENGES ---
    'sql-high-earners': {
        'id': 'sql-high-earners',
        'title': 'Filter & Sort Employees',
        'language': 'sql',
        'difficulty': 'Beginner',
        'prompt': (
            'Write a SQL `SELECT` query against table `employees(id, name, department, salary)` '
            'that returns `name` and `salary` for employees in `"Engineering"` earning more than `80000`, '
            'ordered by `salary` descending.'
        ),
        'starter_code': (
            'SELECT name, salary\n'
            'FROM employees\n'
            '-- Add WHERE and ORDER BY clauses\n;'
        ),
        'hint': "Use WHERE department = 'Engineering' AND salary > 80000 ORDER BY salary DESC.",
        'setup_sql': (
            'CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, department TEXT, salary INTEGER);'
            "INSERT INTO employees VALUES (1, 'Maya', 'Engineering', 95000);"
            "INSERT INTO employees VALUES (2, 'Liam', 'Sales', 88000);"
            "INSERT INTO employees VALUES (3, 'Noah', 'Engineering', 76000);"
            "INSERT INTO employees VALUES (4, 'Zoe', 'Engineering', 112000);"
        ),
        'test_cases': [
            {
                'label': 'Returns Engineering salaries > 80000 sorted DESC',
                'expected_columns': ['name', 'salary'],
                'expected_rows': [['Zoe', 112000], ['Maya', 95000]],
            },
        ],
    },
    'sql-dept-avg': {
        'id': 'sql-dept-avg',
        'title': 'Department Average Salary',
        'language': 'sql',
        'difficulty': 'Intermediate',
        'prompt': (
            'Write a SQL query on `employees(id, name, department, salary)` returning '
            '`department` and `ROUND(AVG(salary), 0) AS avg_salary` for each department, '
            'ordered by `avg_salary` descending.'
        ),
        'starter_code': (
            'SELECT department, ROUND(AVG(salary), 0) AS avg_salary\n'
            'FROM employees\n'
            '-- Group and sort results\n;'
        ),
        'hint': 'Use GROUP BY department ORDER BY avg_salary DESC.',
        'setup_sql': (
            'CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, department TEXT, salary INTEGER);'
            "INSERT INTO employees VALUES (1, 'Maya', 'Engineering', 100000);"
            "INSERT INTO employees VALUES (2, 'Zoe', 'Engineering', 120000);"
            "INSERT INTO employees VALUES (3, 'Liam', 'Sales', 80000);"
            "INSERT INTO employees VALUES (4, 'Ava', 'Sales', 90000);"
        ),
        'test_cases': [
            {
                'label': 'Aggregates average salary per department DESC',
                'expected_columns': ['department', 'avg_salary'],
                'expected_rows': [['Engineering', 110000.0], ['Sales', 85000.0]],
            },
        ],
    },

    # --- HTML & CSS CHALLENGES ---
    'html-profile-card': {
        'id': 'html-profile-card',
        'title': 'Accessible Profile Card',
        'language': 'html',
        'difficulty': 'Beginner',
        'prompt': (
            'Create a semantic card inside `<article class="profile-card">` containing an '
            '`<h2>` heading with a name, a `<p>` bio, and a `<button type="button">` labeled `"Follow"`.'
        ),
        'starter_code': (
            '<style>\n'
            '  .profile-card {\n'
            '    padding: 16px;\n'
            '    border-radius: 12px;\n'
            '    background: #161b2e;\n'
            '    color: #f8fafc;\n'
            '    font-family: system-ui, sans-serif;\n'
            '  }\n'
            '</style>\n'
            '<article class="profile-card">\n'
            '  <!-- Add h2, p, and button elements here -->\n'
            '</article>\n'
        ),
        'hint': 'Include <h2>...</h2>, <p>...</p>, and <button type="button">Follow</button> inside article.profile-card.',
        'test_cases': [
            {'label': 'Has <article class="profile-card">', 'selector': 'article.profile-card', 'exists': True},
            {'label': 'Has <h2> heading inside card', 'selector': 'article.profile-card h2', 'non_empty': True},
            {'label': 'Has <p> bio inside card', 'selector': 'article.profile-card p', 'non_empty': True},
            {'label': 'Has Follow <button>', 'selector': 'article.profile-card button', 'text_includes': 'follow'},
        ],
    },
}

_SKILL_TO_CHALLENGE_IDS = {
    'Python': ['py-sum-evens', 'py-word-freq'],
    'Programming': ['py-sum-evens', 'py-two-sum'],
    'Programming Fundamentals': ['py-sum-evens', 'py-word-freq'],
    'Python or Java': ['py-sum-evens', 'py-oop-bank'],
    'Python or JavaScript': ['py-sum-evens', 'js-filter-adults'],
    'Scripting (Bash/Python)': ['py-word-freq'],
    'Object-Oriented Programming': ['py-oop-bank'],
    'Backend Frameworks': ['py-word-freq', 'py-two-sum'],
    'RESTful APIs': ['py-word-freq', 'js-group-by'],
    'REST & GraphQL APIs': ['js-group-by'],
    'Unit & Integration Testing': ['py-sum-evens'],
    'Test Automation': ['py-sum-evens', 'js-filter-adults'],
    'ETL & Data Pipelines': ['py-word-freq', 'sql-dept-avg'],
    'Feature Engineering': ['py-sum-evens', 'py-word-freq'],
    'Machine Learning Algorithms': ['py-two-sum'],
    'JavaScript': ['js-filter-adults', 'js-group-by'],
    'TypeScript': ['js-filter-adults', 'js-group-by'],
    'React or Angular': ['js-filter-adults', 'js-group-by'],
    'Local Storage & State Management': ['js-group-by'],
    'JSON & Schema Validation': ['js-group-by'],
    'Async Web Testing': ['js-filter-adults'],
    'Playwright': ['js-filter-adults'],
    'Selenium or Playwright': ['py-sum-evens', 'js-filter-adults'],
    'XPath & CSS Selectors': ['html-profile-card'],
    'SQL': ['sql-high-earners', 'sql-dept-avg'],
    'SQL Basics': ['sql-high-earners'],
    'Database Design': ['sql-high-earners', 'sql-dept-avg'],
    'Data Warehousing': ['sql-dept-avg'],
    'HTML': ['html-profile-card'],
    'CSS': ['html-profile-card'],
    'Responsive Design': ['html-profile-card'],
    'Web Accessibility': ['html-profile-card'],
}


def get_coding_challenges_for_skill(skill_name):
    """Return ordered list of coding challenge dicts for a technical skill, or []."""
    if not skill_name:
        return []
    ids = _SKILL_TO_CHALLENGE_IDS.get(skill_name)
    if ids is None:
        lower = skill_name.lower()
        if 'python' in lower:
            ids = ['py-sum-evens']
        elif 'javascript' in lower or 'typescript' in lower:
            ids = ['js-filter-adults']
        elif 'sql' in lower:
            ids = ['sql-high-earners']
        elif 'html' in lower or 'css' in lower:
            ids = ['html-profile-card']
        else:
            ids = []
    return [CHALLENGES[cid] for cid in ids if cid in CHALLENGES]


def is_coding_skill(skill_name):
    """Return True if the skill has at least one interactive coding challenge."""
    return len(get_coding_challenges_for_skill(skill_name)) > 0
