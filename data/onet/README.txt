O*NET PUBLIC DATA IMPORT

1. Download the O*NET database CSV package from:
   https://www.onetcenter.org/database.html
2. From the downloaded package, copy the occupation titles file (usually named
   "Occupation Data.csv") and the skills file (usually named "Skills.csv") into
   this folder. Keep the original downloaded filenames.
3. From the project root, run:
   python import_onet.py --dir data/onet
4. Start the application again with: python app.py

The importer maps O*NET occupation titles/descriptions and occupation-skill
relationships into the app's SQLite database. It uses O*NET importance (IM)
ratings and rounds them to the project's 1–5 required-level scale. That 1–5
mapping is a project interpretation, not an official O*NET proficiency scale.

The sample CSVs in ../ are retained as starter/demo data. Do not describe them
as official public data. Assessment questions remain project-curated, and
course links must be verified and added by the admin (or loaded from a separate
licensed course catalogue). O*NET describes occupational requirements; it does
not measure a student's actual ability.

Attribution: O*NET Database, U.S. Department of Labor, Employment and Training
Administration. Review the current O*NET licence and attribution requirements
before distribution: https://www.onetcenter.org/database.html
