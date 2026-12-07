"""Restore only into an isolated, automatically generated verification database."""
from contextlib import contextmanager, closing
import gzip
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.db import connection


def pg_environment():
    config = connection.settings_dict
    env = os.environ.copy()
    env['PGPASSWORD'] = str(config.get('PASSWORD') or '')
    for key in ('sslmode', 'sslrootcert', 'sslcert', 'sslkey'):
        value = config.get('OPTIONS', {}).get(key)
        if value:
            env[f'PG{key.upper()}'] = str(value)
    return env


def pg_arguments(database=None):
    config = connection.settings_dict
    args = ['--dbname', str(database or config['NAME'])]
    for flag, key in [('--host', 'HOST'), ('--port', 'PORT'), ('--username', 'USER')]:
        if config.get(key):
            args.extend([flag, str(config[key])])
    return args


@contextmanager
def restored_database(backup):
    path = Path(backup)
    if path.name.startswith('sqlite_'):
        with TemporaryDirectory(prefix='focul_restore_') as directory:
            target = Path(directory) / 'restored.sqlite3'
            with gzip.open(path, 'rb') as source, target.open('wb') as output:
                shutil.copyfileobj(source, output)
            with closing(sqlite3.connect(target)) as restored:
                if restored.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise RuntimeError('Backup SQLite invalid.')
                yield restored
        return
    if not path.name.startswith('postgres_') or connection.vendor != 'postgresql':
        raise ValueError('Tip de backup incompatibil.')
    import psycopg2
    from psycopg2 import sql
    config = connection.settings_dict
    params = dict(dbname=config['NAME'], user=config['USER'], password=config['PASSWORD'],
                  host=config['HOST'], port=config['PORT'], **config.get('OPTIONS', {}))
    # This generated name is the only database this function creates or drops.
    name = 'focul_verify_' + uuid4().hex
    with closing(psycopg2.connect(**params)) as admin:
        admin.autocommit = True
        with admin.cursor() as cursor:
            cursor.execute(sql.SQL('CREATE DATABASE {} TEMPLATE template0').format(sql.Identifier(name)))
        try:
            with TemporaryDirectory(prefix='focul_restore_') as directory:
                dump = Path(directory) / 'restore.sql'
                with gzip.open(path, 'rb') as source, dump.open('wb') as output:
                    shutil.copyfileobj(source, output)
                with dump.open('rb') as source:
                    result = subprocess.run(
                        ['psql', '-X', '--set', 'ON_ERROR_STOP=1', *pg_arguments(name)],
                        env=pg_environment(), stdin=source, capture_output=True,
                    )
                if result.returncode:
                    raise RuntimeError('Restaurarea PostgreSQL de verificare a eșuat.')
            restored = psycopg2.connect(**{**params, 'dbname': name})
            try:
                yield restored
            finally:
                restored.close()
        finally:
            with admin.cursor() as cursor:
                cursor.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(name)))


def verification_counts(backup):
    tables = ['auth_user', 'quizzes_quizattempt', 'quizzes_quizattemptanswer', 'quizzes_userquestionprogress']
    with restored_database(backup) as restored:
        cursor = restored.cursor()
        try:
            return {table: _count(cursor, table) for table in tables}
        finally:
            cursor.close()


def _count(cursor, table):
    cursor.execute(f'SELECT COUNT(*) FROM {table}')  # Fixed allowlist above, never user input.
    return cursor.fetchone()[0]
