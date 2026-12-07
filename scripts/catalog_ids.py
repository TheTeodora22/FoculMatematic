"""Assign once, then preserve catalog UUIDs. Use --check in CI."""
import argparse
import json
from pathlib import Path
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    seen = set()
    changed = 0
    for path in sorted((ROOT / 'data/quizzes').glob('clasa_*/*.json')):
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        entries = [data, *data.get('questions', [])]
        entries += [o for q in data.get('questions', []) for o in q.get('options', [])]
        dirty = False
        for entry in entries:
            if not entry.get('id'):
                if args.check:
                    raise ValueError(f'{path.name}: missing ID')
                entry['id'] = str(uuid4())
                dirty = True
            key = UUID(entry['id'])
            if key in seen:
                raise ValueError(f'{path.name}: duplicate ID {key}')
            seen.add(key)
        if dirty:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            changed += 1
    print(f'{len(seen)} IDs validated; {changed} files updated.')


if __name__ == '__main__':
    main()
