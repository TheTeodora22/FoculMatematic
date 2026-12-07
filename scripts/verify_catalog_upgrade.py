"""Migrate and import on a temporary SQLite copy; keep the source untouched."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FoculMatematicProiect.settings')
import django
django.setup()
from django.conf import settings

database = settings.DATABASES['default']
if database['ENGINE'] != 'django.db.backends.sqlite3':
    raise SystemExit('This local-copy verifier is for SQLite. PostgreSQL round trips run in CI.')
with TemporaryDirectory(prefix='focul_upgrade_') as directory:
    copy = Path(directory)/'copy.sqlite3'
    with closing(sqlite3.connect(str(database['NAME']))) as source, closing(sqlite3.connect(copy)) as target:
        source.backup(target)
    tables = ['quizzes_quizattempt', 'quizzes_quizattemptanswer', 'quizzes_userquestionprogress']
    def history():
        with closing(sqlite3.connect(copy)) as db:
            return {table: db.execute(f'SELECT * FROM {table} ORDER BY id').fetchall() for table in tables}
    original_history = history()
    env = os.environ.copy()
    env['DATABASE_URL'] = 'sqlite:///' + copy.as_posix()
    env['DEBUG'] = 'True'
    for command in (['migrate', '--noinput'], ['seed_quizzes', '--dry-run'], ['seed_quizzes']):
        result = subprocess.run([sys.executable, '-X', 'utf8', 'manage.py', *command], cwd=ROOT, env=env,
                                capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            print(result.stderr[-6000:])
            raise SystemExit(result.returncode)
        print('\n'.join(result.stdout.splitlines()[-5:]))
    if history() != original_history:
        raise SystemExit('History changed during import; real database has not been touched.')
    print('Migration, dry run and actual catalog import passed; student history is unchanged on the isolated copy.')
