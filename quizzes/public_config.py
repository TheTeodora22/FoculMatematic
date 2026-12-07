"""Presentation data for training, with answer keys retained on the server."""
from copy import deepcopy
import hashlib
import hmac
import random

from django.conf import settings


def pair_permutation(question):
    pairs = (question.interactive_data or {}).get('pairs', [])
    order = list(range(len(pairs)))
    seed = hmac.new(settings.SECRET_KEY.encode(), f'match:{question.pk}'.encode(), hashlib.sha256).digest()
    random.Random(seed).shuffle(order)
    return order


def config(question, solved=False):
    data = deepcopy(question.interactive_data or {})
    kind, mode = question.question_type, data.get('mode')
    if kind == 'vector_workbench':
        from .vector_workbench import public_config
        return public_config(data)
    pairs = data.get('pairs', [])
    field = 'right' if pairs and 'right' in pairs[0] else 'result'
    if pairs and field in pairs[0]:
        order = list(range(len(pairs))) if solved else pair_permutation(question)
        data['match_choices'] = [pairs[i][field] for i in order]
        if not solved:
            for pair in pairs:
                pair.pop(field, None)
            if 'right_order' in data:
                data['right_order'] = list(range(len(pairs)))
            if 'result_order' in data:
                data['result_order'] = list(range(len(pairs)))
    if solved:
        return data
    # Keep shapes/field names needed to construct forms, never their expected values.
    if 'answers' in data:
        data['answers'] = {key: None for key in data['answers']}
    for key in list(data):
        if key.startswith('correct_') or key in {'answer', 'answer_tick', 'error_index', 'error_column', 'last_digit'}:
            if key == 'correct_result':
                data['result_width'] = len(str(data[key]))
            data.pop(key)
    for key in ('borrow_columns', 'carry_columns', 'remainders', 'cycle', 'reverse_nodes'):
        if key in data:
            data[key] = [None] * len(data[key])
    if 'inverse_operations' in data:
        data['inverse_operations'] = [{'op': '?', 'value': '?'} for _ in data['inverse_operations']]
    if kind == 'factor_builder':
        data['common_factor'] = data['result'] = None
        data['inner_terms'] = [None] * len(data.get('inner_terms', []))
    if kind == 'column_division':
        data['quotient'] = data['remainder'] = None
    if kind == 'operation_chain':
        for step in data.get('steps', []):
            step['result'] = None
    if kind == 'fraction_reduce_path':
        for step in data.get('steps', []):
            for key in ('factor', 'numerator', 'denominator'):
                step[key] = None
    if kind == 'prime_workbench':
        for test in data.get('tests', []):
            test.pop('remainder', None)
    if kind == 'fraction_scale' and mode != 'restore':
        data['result_numerator'] = data['result_denominator'] = None
    if kind == 'unit_reduction':
        data['value_limit'] = max(1000, int(data.get('initial_value', 1)) * int(data.get('target_quantity', 1)) * 2)
        data['target_value'] = None
    if kind in {'operation_workbench', 'power_rule_chain'}:
        for stage in data.get('stages', []):
            stage['result'] = stage['exponent'] = stage['answer'] = None
    if kind in {'division_relation', 'power_builder'}:
        if data.get('missing'):
            data[data['missing']] = None
    if kind == 'power_builder':
        if mode == 'compose':
            data['base'] = data['exponent'] = data['value'] = None
        elif mode == 'expand':
            data['factors'] = [None] * len(data.get('factors', []))
    if kind in {'power_compare', 'fraction_compare'}:
        data.pop('relation', None)
    if kind == 'power_order':
        for item in data.get('items', []):
            item.pop('value', None)
    if kind == 'binary_toggle':
        data['binary'] = '?' * len(data.get('binary', ''))
    if kind == 'divisibility_sort':
        for card in data.get('cards', []):
            card.pop('zone', None)
    rows = data.get('rows', [])
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict) and row.get('missing'):
                row[row['missing']] = None
    if kind == 'missing_digits':
        for slot in data.get('missing', []):
            key, index = slot.split(':')
            value = list(str(data[key]))
            value[int(index)] = '?'
            data[key] = ''.join(value)
    if kind == 'base_values' and mode == 'missing_digits':
        for index in data.get('missing_indices', []):
            data['digits'][index] = None
    return data


def translate_matches(question, values):
    """Convert public choice positions into server-side indices before evaluation."""
    if not isinstance(values, dict):
        return values
    data = question.interactive_data or {}
    pairs = data.get('pairs', [])
    if not pairs or not any(k in pairs[0] for k in ('right', 'result')):
        return values
    if question.question_type == 'reverse_method':
        return values  # This form submits the selected text rather than an index.
    if question.question_type == 'algebra_workbench' and 'options' in data:
        return values
    order = pair_permutation(question)
    result = dict(values)
    for key, value in values.items():
        if str(key).isdigit() or str(key).startswith(('match_', 'match:')):
            try:
                index = int(value)
                if index < 0 or index >= len(order):
                    raise ValueError('choice out of range')
                result[key] = str(order[index])
            except (TypeError, ValueError):
                raise ValueError('Pereche invalidă.')
    return result
