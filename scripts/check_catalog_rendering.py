"""Exercise the actual JS renderers with server-filtered catalog payloads."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'FoculMatematicProiect.settings')
import django
django.setup()
from quizzes.public_config import config
from quizzes.catalog_identity import validate_identity

rows = []
for path in sorted((ROOT / 'data/quizzes').glob('clasa_*/*.json')):
    payload = json.loads(path.read_text(encoding='utf-8-sig'))
    validate_identity(payload, path.name)
    for item in payload.get('questions', []):
        question = SimpleNamespace(pk=len(rows)+1, question_type=item.get('type', 'multiple_choice'),
                                   interactive_data=item.get('interactive', {}))
        for solved in (False, True):
            data = {'id': question.pk, 'text': item['text'], 'type': question.question_type,
                    'status': 'correct' if solved else 'unanswered', 'interactive': config(question, solved),
                    'options': [{'id': i+1, 'text': o['text']} for i, o in enumerate(item.get('options', []))]}
            if solved and question.question_type == 'vector_workbench':
                from quizzes.vector_workbench import solved_values
                data['solvedValues'] = solved_values(question.interactive_data)
            rows.append({'source': path.name, 'question': data})
with TemporaryDirectory() as directory:
    path = Path(directory) / 'payloads.json'
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
    subprocess.run(['node', str(ROOT/'scripts/check_catalog_rendering.cjs'), str(path)], cwd=ROOT, check=True)
