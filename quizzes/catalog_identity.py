"""Bind versioned content to existing records without deleting student history."""
from uuid import UUID

from django.db.models import Q


def identifier(data):
    value = data.get('id')
    return UUID(str(value)) if value else None


def bind(model, scope, data, text_field='text'):
    from .seed_loader import SeedValidationError
    key = identifier(data)
    manager = model.all_objects
    if key:
        existing = manager.filter(catalog_id=key).first()
        if existing:
            if any(getattr(existing, field) != value for field, value in scope.items()):
                raise SeedValidationError(f'Identificator mutat între părinți: {key}')
            return existing, False
    texts = [data[text_field].strip(), *data.get('legacy_texts', [])]
    candidates = manager.filter(**scope, **{f'{text_field}__in': texts})
    if key and candidates.filter(**{text_field: data[text_field].strip()}).exclude(catalog_id__isnull=True).exclude(catalog_id=key).exists():
        raise SeedValidationError(f'Identificator schimbat pentru un conținut existent: {key}; import anulat.')
    candidates = candidates.filter(Q(catalog_id__isnull=True) | Q(catalog_id=key))
    if candidates.count() > 1:
        raise SeedValidationError(f'Asociere ambiguă pentru {key or texts[0]}; import anulat.')
    existing = candidates.first()
    if existing:
        if key:
            existing.catalog_id = key
            existing.save(update_fields=['catalog_id'])
        return existing, False
    return model(**scope, catalog_id=key), True


def validate_identity(data, source):
    from .seed_loader import SeedValidationError
    seen = set()
    identified = bool(data.get('id'))
    entries = [data]
    entries.extend(data.get('questions', []))
    entries.extend(o for q in data.get('questions', []) for o in q.get('options', []))
    for entry in entries:
        if identified and not entry.get('id'):
            raise SeedValidationError(f'{source}: identificator lipsă.')
        try:
            key = identifier(entry)
        except (ValueError, TypeError, AttributeError) as exc:
            raise SeedValidationError(f'{source}: identificator UUID invalid.') from exc
        if key:
            if key in seen:
                raise SeedValidationError(f'{source}: identificator duplicat: {key}')
            seen.add(key)
    for question in data.get('questions', []):
        if identified and not question.get('explanation', '').strip():
            raise SeedValidationError(f'{source}: explicație lipsă.')
        options = question.get('options', [])
        texts = [o['text'].strip() for o in options]
        if len(set(texts)) != len(texts):
            raise SeedValidationError(f'{source}: variante duplicate.')
    return seen
