"""Curated individual career profiles and role-specific skill mappings.

These profiles supplement O*NET 31.1 by exposing distinct selectable careers for
specialized technical roles (e.g., QA, SDET, Frontend, Backend, DevOps, AI/ML)
with role-specific skill requirements instead of grouping multiple distinct jobs
under one generic record.

All curated 1-5 required levels are documented project-estimated proficiency
targets (source='curated'), clearly separated from raw O*NET Importance/Level data.
"""

CURATED_CAREERS = [
    {
        'name': 'Java Developer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Design, develop, test, and maintain scalable backend services and enterprise applications using Java and Spring ecosystems.',
        'responsibilities': '\n'.join([
            'Design object-oriented Java applications and RESTful backend microservices.',
            'Build and maintain data access layers using Spring Boot, Hibernate/JPA, and SQL.',
            'Write unit and integration tests using JUnit and Mockito.',
            'Participate in code reviews, debugging, and performance tuning in production.',
        ]),
        'alt_titles': ['Core Java Developer', 'Java Backend Developer', 'Spring Boot Developer', 'J2EE Developer'],
        'skills': [
            ('Java', 5, 'High'),
            ('Object-Oriented Programming', 5, 'High'),
            ('Spring Boot', 4, 'High'),
            ('RESTful APIs', 4, 'High'),
            ('SQL', 4, 'High'),
            ('Unit & Integration Testing', 4, 'High'),
            ('Git', 3, 'Medium'),
        ],
    },
    {
        'name': 'Frontend Developer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Build responsive, accessible, and interactive client-side web interfaces using modern HTML, CSS, JavaScript, and UI frameworks.',
        'responsibilities': '\n'.join([
            'Translate UI/UX wireframes into responsive, cross-browser web interfaces.',
            'Develop reusable components in modern JavaScript/TypeScript frameworks.',
            'Integrate frontend applications with backend REST/GraphQL APIs.',
            'Optimize page load performance, state management, and web accessibility.',
        ]),
        'alt_titles': ['Front-End Engineer', 'React Developer', 'Angular Developer', 'UI Developer'],
        'skills': [
            ('HTML', 5, 'High'),
            ('CSS', 5, 'High'),
            ('JavaScript', 5, 'High'),
            ('TypeScript', 4, 'High'),
            ('React or Angular', 4, 'High'),
            ('Responsive Design', 4, 'High'),
            ('Web Accessibility', 3, 'Medium'),
            ('Git', 3, 'Medium'),
        ],
    },
    {
        'name': 'Backend Developer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Architect server-side logic, APIs, authentication workflows, and databases that power web and mobile applications.',
        'responsibilities': '\n'.join([
            'Design and implement secure RESTful APIs and server-side business logic.',
            'Model relational and NoSQL databases and optimize complex SQL queries.',
            'Implement authentication, authorization, caching, and error handling.',
            'Containerize services and collaborate with frontend and DevOps teams.',
        ]),
        'alt_titles': ['Back-End Engineer', 'Server-Side Developer', 'API Developer', 'Node.js Developer'],
        'skills': [
            ('Python or Java', 5, 'High'),
            ('RESTful APIs', 5, 'High'),
            ('SQL', 5, 'High'),
            ('Database Design', 4, 'High'),
            ('Authentication & Security', 4, 'High'),
            ('Docker', 3, 'Medium'),
            ('Git', 4, 'High'),
        ],
    },
    {
        'name': 'Full Stack Developer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Develop end-to-end web applications spanning frontend user interfaces, backend APIs, and database persistence.',
        'responsibilities': '\n'.join([
            'Build responsive frontend views using HTML, CSS, JavaScript, and modern frameworks.',
            'Develop backend endpoints, business logic, and authentication flows.',
            'Design database schemas, write queries, and manage schema migrations.',
            'Deploy, test, and maintain full-stack web features across environments.',
        ]),
        'alt_titles': ['Full-Stack Software Engineer', 'MERN Stack Developer', 'MEAN Stack Developer'],
        'skills': [
            ('HTML', 4, 'High'),
            ('CSS', 4, 'High'),
            ('JavaScript', 5, 'High'),
            ('React or Angular', 4, 'High'),
            ('Backend Frameworks', 4, 'High'),
            ('SQL', 4, 'High'),
            ('RESTful APIs', 4, 'High'),
            ('Git', 4, 'High'),
        ],
    },
    {
        'name': 'Automation Test Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Design, build, and maintain automated test suites for web, API, and regression testing to ensure reliable software releases.',
        'responsibilities': '\n'.join([
            'Develop and maintain automated UI and API test scripts using Selenium or Playwright.',
            'Build reusable test frameworks, page objects, and data-driven test suites.',
            'Integrate automated test runs into CI/CD pipelines and analyze test failures.',
            'Validate backend data integrity with SQL queries and API assertions.',
        ]),
        'alt_titles': ['Test Automation Engineer', 'QA Automation Engineer'],
        'skills': [
            ('Programming Fundamentals', 4, 'High'),
            ('Python or Java', 4, 'High'),
            ('Selenium or Playwright', 4, 'High'),
            ('Test Automation', 5, 'High'),
            ('API Testing', 4, 'High'),
            ('SQL', 3, 'Medium'),
            ('Git', 3, 'Medium'),
            ('Test Framework Knowledge', 4, 'High'),
        ],
    },
    {
        'name': 'Manual Test Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Plan and execute manual functional, exploratory, and regression test cases to uncover defects before software release.',
        'responsibilities': '\n'.join([
            'Analyze product requirements to write clear, comprehensive test scenarios and test cases.',
            'Execute manual functional, smoke, sanity, and regression test cycles.',
            'Document reproducible defects with steps, screenshots, and severity in Jira.',
            'Verify bug fixes and verify database records using basic SQL queries.',
        ]),
        'alt_titles': ['Manual QA Tester', 'Software Tester', 'Functional Test Engineer'],
        'skills': [
            ('Software Testing Fundamentals', 5, 'High'),
            ('Test Case Design', 5, 'High'),
            ('Test Execution', 4, 'High'),
            ('Bug Reporting', 4, 'High'),
            ('Jira', 4, 'High'),
            ('Regression Testing', 4, 'High'),
            ('SQL Basics', 3, 'Medium'),
        ],
    },
    {
        'name': 'QA Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Ensure end-to-end software quality through test planning, risk assessment, defect management, and automated/manual verification.',
        'responsibilities': '\n'.join([
            'Define QA test plans, acceptance criteria, and release quality gates.',
            'Coordinate functional, API, regression, and user acceptance testing.',
            'Collaborate with developers and product owners within Agile sprint cycles.',
            'Track defect metrics and drive continuous quality improvements.',
        ]),
        'alt_titles': ['Quality Assurance Engineer', 'Software QA Analyst'],
        'skills': [
            ('Software Testing Fundamentals', 4, 'High'),
            ('Test Planning & Strategy', 4, 'High'),
            ('Test Case Design', 4, 'High'),
            ('Bug Reporting', 4, 'High'),
            ('API Testing', 3, 'Medium'),
            ('Test Automation', 3, 'Medium'),
            ('SQL', 3, 'Medium'),
            ('Agile & Scrum', 3, 'Medium'),
        ],
    },
    {
        'name': 'SDET',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Bridge software development and quality engineering by architecting test frameworks, test harnesses, and CI quality automation.',
        'responsibilities': '\n'.join([
            'Architect scalable automated test frameworks and mock/stub test harnesses.',
            'Write unit, integration, contract, and end-to-end automated tests alongside feature code.',
            'Embed automated quality gates, coverage checks, and test reporting into CI/CD.',
            'Debug complex system defects across application code and test infrastructure.',
        ]),
        'alt_titles': ['Software Development Engineer in Test', 'Software Engineer in Test'],
        'skills': [
            ('Programming Fundamentals', 4, 'High'),
            ('Python or Java', 4, 'High'),
            ('Test Automation', 5, 'High'),
            ('Test Framework Architecture', 4, 'High'),
            ('CI/CD Pipelines', 4, 'High'),
            ('API Testing', 4, 'High'),
            ('Unit & Integration Testing', 4, 'High'),
            ('Git', 4, 'High'),
        ],
    },
    {
        'name': 'Selenium Automation Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Specialize in browser-based UI test automation using Selenium WebDriver, Page Object Model, and JVM/Python test runners.',
        'responsibilities': '\n'.join([
            'Build cross-browser Selenium WebDriver test suites using the Page Object Model.',
            'Write resilient XPath and CSS locator strategies for dynamic web elements.',
            'Configure parallel test execution with TestNG/JUnit and Selenium Grid.',
            'Integrate Selenium suites with Git and CI/CD pipelines.',
        ]),
        'alt_titles': ['Selenium QA Engineer', 'Selenium Tester'],
        'skills': [
            ('Java', 4, 'High'),
            ('Selenium WebDriver', 5, 'High'),
            ('TestNG or JUnit', 4, 'High'),
            ('Page Object Model', 4, 'High'),
            ('XPath & CSS Selectors', 4, 'High'),
            ('Git', 3, 'Medium'),
            ('CI/CD Pipelines', 3, 'Medium'),
        ],
    },
    {
        'name': 'Playwright Automation Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Develop fast, reliable end-to-end web and API automation suites using Microsoft Playwright with JavaScript or TypeScript.',
        'responsibilities': '\n'.join([
            'Author reliable end-to-end browser tests in Playwright with TypeScript/JavaScript.',
            'Use auto-waiting, network interception, and trace viewer for flake-free suites.',
            'Combine UI flows with Playwright API request testing in CI pipelines.',
            'Maintain shared fixtures, page objects, and HTML/trace reporting.',
        ]),
        'alt_titles': ['Playwright QA Engineer', 'Playwright SDET'],
        'skills': [
            ('JavaScript', 4, 'High'),
            ('TypeScript', 4, 'High'),
            ('Playwright', 5, 'High'),
            ('API Testing', 4, 'High'),
            ('Async Web Testing', 4, 'High'),
            ('Git', 3, 'Medium'),
            ('CI/CD Pipelines', 3, 'Medium'),
        ],
    },
    {
        'name': 'API Test Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Verify backend REST and GraphQL services for contract compliance, authentication, edge cases, and data accuracy.',
        'responsibilities': '\n'.join([
            'Design and execute automated and Postman-based API test collections.',
            'Validate HTTP status codes, JSON schemas, payloads, and OAuth/JWT authentication.',
            'Verify backend state changes and database integrity using SQL.',
            'Run API regression suites automatically in continuous integration.',
        ]),
        'alt_titles': ['API QA Engineer', 'Backend Test Engineer', 'Postman Automation Tester'],
        'skills': [
            ('REST & GraphQL APIs', 5, 'High'),
            ('API Testing', 5, 'High'),
            ('Postman', 4, 'High'),
            ('Python or JavaScript', 4, 'High'),
            ('JSON & Schema Validation', 4, 'High'),
            ('Authentication & OAuth', 3, 'Medium'),
            ('SQL', 3, 'Medium'),
        ],
    },
    {
        'name': 'Performance Test Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Evaluate application speed, scalability, throughput, and stability under load using JMeter, k6, and profiling tools.',
        'responsibilities': '\n'.join([
            'Model realistic user workloads and write load, stress, spike, and endurance scripts.',
            'Execute performance tests using JMeter, k6, or Gatling.',
            'Monitor CPU, memory, database queries, and latency bottlenecks via APM tools.',
            'Deliver performance benchmark reports and tuning recommendations.',
        ]),
        'alt_titles': ['Load Test Engineer', 'JMeter Test Engineer', 'Performance QA Engineer'],
        'skills': [
            ('Performance Testing', 5, 'High'),
            ('JMeter or k6', 5, 'High'),
            ('Load & Stress Modeling', 4, 'High'),
            ('Application Profiling', 4, 'High'),
            ('Monitoring & APM', 4, 'High'),
            ('SQL', 3, 'Medium'),
            ('Linux Fundamentals', 3, 'Medium'),
        ],
    },
    {
        'name': 'Mobile Application Tester',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Test native and cross-platform Android and iOS mobile applications across devices, OS versions, and network conditions.',
        'responsibilities': '\n'.join([
            'Execute functional, UI, interrupt, and compatibility tests on Android and iOS devices.',
            'Automate mobile test flows using Appium and device cloud platforms.',
            'Inspect mobile API traffic and crash logs to isolate reproducible defects.',
            'Verify app store readiness, offline behavior, and permission handling.',
        ]),
        'alt_titles': ['Mobile QA Engineer', 'Appium Automation Tester', 'Android/iOS Tester'],
        'skills': [
            ('Mobile Testing (Android & iOS)', 5, 'High'),
            ('Appium', 4, 'High'),
            ('Test Case Design', 4, 'High'),
            ('Bug Reporting', 4, 'High'),
            ('Charles Proxy / Network Inspection', 3, 'Medium'),
            ('API Testing', 3, 'Medium'),
            ('Device Compatibility Testing', 4, 'High'),
        ],
    },
    {
        'name': 'DevOps Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Automate software build, test, deployment, container orchestration, and infrastructure operations across cloud environments.',
        'responsibilities': '\n'.join([
            'Build and maintain CI/CD pipelines for automated testing and deployment.',
            'Containerize applications with Docker and orchestrate workloads in Kubernetes.',
            'Provision reproducible infrastructure using Terraform or Infrastructure as Code.',
            'Manage Linux servers, observability alerts, and incident response automation.',
        ]),
        'alt_titles': ['CI/CD Engineer', 'Platform Engineer', 'Build and Release Engineer'],
        'skills': [
            ('Linux Fundamentals', 5, 'High'),
            ('CI/CD Pipelines', 5, 'High'),
            ('Docker', 5, 'High'),
            ('Kubernetes', 4, 'High'),
            ('Infrastructure as Code', 4, 'High'),
            ('Cloud Platforms (AWS/Azure/GCP)', 4, 'High'),
            ('Scripting (Bash/Python)', 4, 'High'),
            ('Git', 4, 'High'),
        ],
    },
    {
        'name': 'Cloud Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Design, deploy, secure, and optimize cloud infrastructure, networking, and managed services on AWS, Azure, or GCP.',
        'responsibilities': '\n'.join([
            'Architect and provision virtual networks, compute, and managed storage in the cloud.',
            'Configure IAM policies, security groups, and encryption best practices.',
            'Automate cloud infrastructure provisioning with Infrastructure as Code.',
            'Monitor cloud reliability, capacity scaling, and resource cost optimization.',
        ]),
        'alt_titles': ['AWS Cloud Engineer', 'Azure Cloud Engineer', 'Cloud Infrastructure Engineer'],
        'skills': [
            ('Cloud Platforms (AWS/Azure/GCP)', 5, 'High'),
            ('Cloud Networking & VPC', 4, 'High'),
            ('Identity & Access Management', 4, 'High'),
            ('Infrastructure as Code', 4, 'High'),
            ('Linux Fundamentals', 4, 'High'),
            ('Docker', 4, 'High'),
            ('Monitoring & Cost Optimization', 3, 'Medium'),
        ],
    },
    {
        'name': 'Machine Learning Engineer',
        'category': 'Technology and IT',
        'education_level': "Master's Degree",
        'description': 'Build, train, evaluate, and deploy production machine learning models and scalable feature pipelines.',
        'responsibilities': '\n'.join([
            'Prepare training datasets, engineer features, and select appropriate ML models.',
            'Train and tune supervised/unsupervised models using scikit-learn or PyTorch.',
            'Evaluate model accuracy, bias, drift, and generalization metrics.',
            'Package and deploy ML models as scalable inference APIs with MLOps monitoring.',
        ]),
        'alt_titles': ['ML Engineer', 'Applied Machine Learning Engineer', 'MLOps Engineer'],
        'skills': [
            ('Python', 5, 'High'),
            ('Statistics', 4, 'High'),
            ('Machine Learning Algorithms', 5, 'High'),
            ('Deep Learning Frameworks', 4, 'High'),
            ('Feature Engineering', 4, 'High'),
            ('Model Deployment & MLOps', 4, 'High'),
            ('SQL', 3, 'Medium'),
            ('Git', 3, 'Medium'),
        ],
    },
    {
        'name': 'AI Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Develop intelligent applications powered by large language models, retrieval-augmented generation, NLP, and deep learning.',
        'responsibilities': '\n'.join([
            'Build AI-powered workflows combining LLMs, embeddings, and RAG pipelines.',
            'Design evaluation benchmarks for accuracy, hallucination control, and latency.',
            'Integrate AI model inference into backend APIs and user-facing applications.',
            'Fine-tune or adapt deep learning models for domain-specific tasks.',
        ]),
        'alt_titles': ['Generative AI Engineer', 'LLM Engineer', 'Applied AI Engineer'],
        'skills': [
            ('Python', 5, 'High'),
            ('Machine Learning Algorithms', 4, 'High'),
            ('Large Language Models & NLP', 5, 'High'),
            ('Prompt & RAG Engineering', 4, 'High'),
            ('Deep Learning Frameworks', 4, 'High'),
            ('RESTful APIs', 4, 'High'),
            ('Evaluation & Safety Testing', 4, 'High'),
        ],
    },
    {
        'name': 'Cybersecurity Analyst',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Monitor security events, investigate threats, assess vulnerabilities, and protect organizational systems and networks.',
        'responsibilities': '\n'.join([
            'Monitor SIEM dashboards and investigate suspicious security alerts.',
            'Conduct vulnerability scans and coordinate timely patch remediation.',
            'Perform incident triage, containment, and root-cause security analysis.',
            'Support security audits, access reviews, and compliance controls.',
        ]),
        'alt_titles': ['SOC Analyst', 'Security Analyst', 'Information Security Specialist'],
        'skills': [
            ('Network Security', 5, 'High'),
            ('SIEM & Threat Monitoring', 5, 'High'),
            ('Vulnerability Assessment', 4, 'High'),
            ('Incident Response', 4, 'High'),
            ('Linux Fundamentals', 4, 'High'),
            ('Security Compliance', 3, 'Medium'),
            ('Scripting (Bash/Python)', 3, 'Medium'),
        ],
    },
    {
        'name': 'Network Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Design, configure, monitor, and troubleshoot enterprise LAN/WAN networks, routers, switches, firewalls, and VPNs.',
        'responsibilities': '\n'.join([
            'Configure and maintain routers, switches, VLANs, and routing protocols.',
            'Manage enterprise firewalls, VPN tunnels, and network segmentation.',
            'Diagnose packet loss, latency, DNS, and connectivity outages.',
            'Document network topology and plan capacity upgrades.',
        ]),
        'alt_titles': ['Network Administrator', 'Network Operations Engineer', 'NOC Engineer'],
        'skills': [
            ('TCP/IP & Routing Protocols', 5, 'High'),
            ('Switching & VLANs', 5, 'High'),
            ('Firewalls & VPNs', 4, 'High'),
            ('Network Troubleshooting', 5, 'High'),
            ('Cloud Networking & VPC', 3, 'Medium'),
            ('Linux Fundamentals', 3, 'Medium'),
        ],
    },
    {
        'name': 'UI/UX Designer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Research user needs and craft intuitive wireframes, interactive prototypes, visual interfaces, and reusable design systems.',
        'responsibilities': '\n'.join([
            'Conduct user interviews, journey mapping, and usability testing.',
            'Create low- and high-fidelity wireframes and interactive prototypes in Figma.',
            'Maintain accessible component libraries and visual design systems.',
            'Collaborate closely with frontend developers during design handoff.',
        ]),
        'alt_titles': ['Product Designer', 'UX Designer', 'UI Designer', 'Interaction Designer'],
        'skills': [
            ('User Research', 4, 'High'),
            ('Wireframing & Prototyping', 5, 'High'),
            ('Figma', 5, 'High'),
            ('Interaction Design', 4, 'High'),
            ('Design Systems', 4, 'High'),
            ('Usability Testing', 4, 'High'),
            ('Web Accessibility', 3, 'Medium'),
        ],
    },
    {
        'name': 'System Administrator',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Administer Linux and Windows servers, identity directories, backups, patching, and core IT infrastructure reliability.',
        'responsibilities': '\n'.join([
            'Install, configure, patch, and maintain Linux and Windows server environments.',
            'Manage user accounts, permissions, Active Directory, and group policies.',
            'Automate routine administrative tasks using Bash or PowerShell/Python.',
            'Verify system backups, uptime monitoring, and disaster recovery drills.',
        ]),
        'alt_titles': ['SysAdmin', 'Linux System Administrator', 'IT Infrastructure Administrator'],
        'skills': [
            ('Linux Fundamentals', 5, 'High'),
            ('Windows Server Administration', 4, 'High'),
            ('Active Directory & IAM', 4, 'High'),
            ('Backup & Disaster Recovery', 4, 'High'),
            ('Scripting (Bash/Python)', 4, 'High'),
            ('Network Troubleshooting', 4, 'High'),
            ('System Monitoring', 4, 'High'),
        ],
    },
    {
        'name': 'Data Engineer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Build reliable ETL pipelines, data warehouses, and distributed data infrastructure for analytics and machine learning.',
        'responsibilities': '\n'.join([
            'Design and schedule scalable ETL/ELT data pipelines using Python and SQL.',
            'Model analytical schemas in cloud data warehouses and data lakes.',
            'Ensure data quality, lineage, partitioning, and pipeline observability.',
            'Optimize batch and streaming transformations with distributed engines.',
        ]),
        'alt_titles': ['ETL Developer', 'Big Data Engineer', 'Analytics Engineer'],
        'skills': [
            ('Python', 4, 'High'),
            ('SQL', 5, 'High'),
            ('ETL & Data Pipelines', 5, 'High'),
            ('Data Warehousing', 4, 'High'),
            ('Apache Spark / Distributed Processing', 4, 'High'),
            ('Cloud Platforms (AWS/Azure/GCP)', 4, 'High'),
            ('Git', 3, 'Medium'),
        ],
    },
    {
        'name': 'Mobile App Developer',
        'category': 'Technology and IT',
        'education_level': "Bachelor's Degree",
        'description': 'Design and build native or cross-platform Android and iOS mobile applications with smooth UI and offline reliability.',
        'responsibilities': '\n'.join([
            'Implement responsive mobile screens and navigation using Kotlin, Swift, or Flutter.',
            'Connect mobile clients to RESTful APIs and handle local persistence.',
            'Profile memory, battery, and frame-rate performance across devices.',
            'Write unit/UI tests and publish app releases to Play Store / App Store.',
        ]),
        'alt_titles': ['Android Developer', 'iOS Developer', 'Flutter Developer', 'React Native Developer'],
        'skills': [
            ('Mobile App Architecture', 5, 'High'),
            ('Kotlin / Swift / Flutter', 5, 'High'),
            ('RESTful APIs', 4, 'High'),
            ('Local Storage & State Management', 4, 'High'),
            ('UI Performance Optimization', 4, 'High'),
            ('Git', 4, 'High'),
        ],
    },
]

STARTER_ENRICHMENTS = {
    'Data Analyst': {
        'education_level': "Bachelor's Degree",
        'responsibilities': '\n'.join([
            'Collect, clean, and transform structured datasets using SQL, Excel, and Python.',
            'Perform exploratory statistical analysis to identify business trends and anomalies.',
            'Build clear dashboards, charts, and executive KPI reports.',
            'Communicate data-driven findings to product and business stakeholders.',
        ]),
        'alt_titles': ['Junior Data Analyst', 'Reporting Analyst', 'BI Data Analyst'],
    },
    'Python Developer': {
        'education_level': "Bachelor's Degree",
        'responsibilities': '\n'.join([
            'Write clean, maintainable Python code for web backends, automation, and data workflows.',
            'Integrate applications with relational databases using SQL.',
            'Design algorithms, handle exceptions, and write automated tests.',
            'Collaborate using Git version control and web fundamentals.',
        ]),
        'alt_titles': ['Python Software Engineer', 'Python Backend Developer', 'Flask / Django Developer'],
    },
    'Web Developer': {
        'education_level': "Bachelor's Degree",
        'responsibilities': '\n'.join([
            'Build structured, responsive web pages using HTML, CSS, and JavaScript.',
            'Implement interactive client-side features and server-side integrations.',
            'Test cross-browser compatibility and debug layout or scripting issues.',
            'Manage source code changes using Git.',
        ]),
        'alt_titles': ['Web Application Developer', 'Web Programmer'],
    },
}


def sync_curated_careers(c):
    """Idempotently ensure individual curated careers and starter enrichments exist in SQLite."""
    skill_cache = {r[1]: r[0] for r in c.execute('SELECT id, name FROM skills').fetchall()}

    def get_sid(name):
        if name not in skill_cache:
            c.execute('INSERT OR IGNORE INTO skills(name) VALUES(?)', (name,))
            skill_cache[name] = c.execute('SELECT id FROM skills WHERE name=?', (name,)).fetchone()[0]
        return skill_cache[name]

    # Enrich starter careers without overwriting admin modifications to skills
    for sname, info in STARTER_ENRICHMENTS.items():
        row = c.execute('SELECT id, education_level, responsibilities FROM careers WHERE name=?', (sname,)).fetchone()
        if row:
            cid = row[0]
            if not (row[1] or ''):
                c.execute('UPDATE careers SET education_level=? WHERE id=?', (info['education_level'], cid))
            if not (row[2] or ''):
                c.execute('UPDATE careers SET responsibilities=? WHERE id=?', (info['responsibilities'], cid))
            for alt in info['alt_titles']:
                c.execute(
                    'INSERT OR IGNORE INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?)',
                    (cid, alt, '', 'curated'),
                )

    # Ensure each curated individual career exists with its own unique id and skill mapping
    created = 0
    for item in CURATED_CAREERS:
        found = c.execute('SELECT id, source FROM careers WHERE lower(name)=lower(?)', (item['name'],)).fetchone()
        if found:
            cid = found[0]
            # Only fill blank education/responsibilities if empty so admin edits stay intact
            cur_row = c.execute('SELECT education_level, responsibilities FROM careers WHERE id=?', (cid,)).fetchone()
            if not (cur_row[0] or ''):
                c.execute('UPDATE careers SET education_level=? WHERE id=?', (item['education_level'], cid))
            if not (cur_row[1] or ''):
                c.execute('UPDATE careers SET responsibilities=? WHERE id=?', (item['responsibilities'], cid))
        else:
            cur = c.execute(
                '''
                INSERT INTO careers(name, description, onet_code, category, source, education_level, responsibilities, is_active)
                VALUES(?,?,?,?,?,?,?,1)
                RETURNING id
                ''',
                (
                    item['name'],
                    item['description'],
                    None,
                    item['category'],
                    'curated',
                    item['education_level'],
                    item['responsibilities'],
                ),
            )
            cid = cur.fetchone()[0]
            created += 1

        for alt in item.get('alt_titles', []):
            c.execute(
                'INSERT OR IGNORE INTO career_alternate_titles(career_id, title, short_title, source) VALUES(?,?,?,?)',
                (cid, alt, '', 'curated'),
            )

        # Ensure curated career skills are mapped if not modified by admin
        existing_cs = c.execute('SELECT COUNT(*) FROM career_skills WHERE career_id=?', (cid,)).fetchone()[0]
        if existing_cs == 0:
            for sname, req_lv, prio in item['skills']:
                sid = get_sid(sname)
                c.execute(
                    '''
                    INSERT OR IGNORE INTO career_skills(career_id, skill_id, required, priority, importance, onet_level, source)
                    VALUES(?,?,?,?,NULL,NULL,'curated')
                    ''',
                    (cid, sid, req_lv, prio),
                )
    return created
