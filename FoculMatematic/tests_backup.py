from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings


class BackupDbTests(TestCase):
    def test_backup_db_creates_file(self):
        with TemporaryDirectory() as directory, override_settings(BACKUP_DIR=Path(directory)):
            call_command("backup_db")
            pattern = ("sqlite_*.sqlite3.gz" if connection.vendor == "sqlite"
                       else "postgres_*.sql.gz")
            files = list(Path(directory).glob(pattern))
            self.assertEqual(len(files), 1)
            self.assertGreater(files[0].stat().st_size, 0)
