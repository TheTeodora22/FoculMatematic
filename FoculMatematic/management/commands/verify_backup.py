from django.core.management.base import BaseCommand, CommandError
from FoculMatematicProiect.restore_verification import verification_counts


class Command(BaseCommand):
    help = 'Restaurează un backup într-o bază temporară separată și verifică tabelele esențiale.'

    def add_arguments(self, parser):
        parser.add_argument('backup')

    def handle(self, *args, **options):
        try:
            counts = verification_counts(options['backup'])
        except Exception as exc:
            raise CommandError('Verificarea backupului a eșuat; baza aplicației nu a fost modificată.') from exc
        self.stdout.write(self.style.SUCCESS(f'Restaurare verificată: {counts}'))
