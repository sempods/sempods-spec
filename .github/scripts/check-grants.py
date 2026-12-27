#!/usr/bin/env python3
"""Check the grant cases against the reach and intersection rules, and their answers against OpenAPI.

Also check that OpenAPI describes the preconditions of every write (SPS-CRUD-034)."""
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
CASES = yaml.safe_load((ROOT / 'examples/grants/cases.yaml').read_text())
API = yaml.safe_load((ROOT / 'openapi/sempods-core.yaml').read_text())
PERMISSIONS = {'read', 'read**', 'write', 'write**', 'manage**'}
MODES = {'read': 'readable', 'write': 'writable', 'manage': 'manageable'}


def parse(grant):
    """(anchor, action, recursive), or ValueError for a grant SPS-GRANT-005 or 006 rejects."""
    anchor, _, permission = grant.partition('#')
    if permission not in PERMISSIONS or (anchor == '/' and permission not in ('read**', 'manage**')):
        raise ValueError(grant)
    return anchor, permission.removesuffix('**'), permission.endswith('**')


def below(anchor, path):
    return anchor == '/' or path == anchor or path.startswith(anchor + '/')


def reaches(grant, path):
    anchor, _, recursive = grant
    return below(anchor, path) if recursive else path == anchor


def actions(grants, path):
    return {grant[1] for grant in map(parse, grants) if reaches(grant, path)}


def covers(outer, inner):
    if outer[1] != inner[1]:
        return False
    return below(outer[0], inner[0]) if outer[2] else outer == inner


def meet(a, b):
    """What two grants have in common, or None. Two reaches are nested or disjoint."""
    if covers(a, b):
        return b
    if covers(b, a):
        return a
    return None


def widest(grants):
    return {g for g in grants if not any(o != g and covers(o, g) for o in grants)}


def intersect(person, request):
    """SPS-GRANT-028, for each requested grant on its own. A child requested beside its parent keeps
    its own grant, because deleting the parent removes only grants anchored there (SPS-GRANT-017)."""
    held = set(map(parse, person))
    shares = set().union(*(widest({meet(h, wanted) for h in held} - {None}) for wanted in map(parse, request)))
    return {g for g in shares if not any(o != g and o[0] == g[0] and covers(o, g) for o in shares)}


def resolve(node):
    while '$ref' in node:
        target = API
        for part in node['$ref'].removeprefix('#/').split('/'):
            target = target[part]
        node = target
    return node


OPERATIONS = {op['operationId']: {**op, 'parameters': path.get('parameters', []) + op.get('parameters', [])}
              for path in API['paths'].values()
              for op in path.values() if isinstance(op, dict) and 'operationId' in op}


class GrantCases(unittest.TestCase):
    def test_catalogue_and_future_contexts(self):
        seen = set()
        for case in CASES['access']:
            with self.subTest(case['name']):
                for action, mode in MODES.items():
                    actual = [c for c in CASES['registered'] if action in actions(case['grants'], c)]
                    self.assertEqual(actual, case.get(mode, []))
                for path, expected in case.get('future', {}).items():
                    self.assertNotIn(path, CASES['registered'])
                    self.assertEqual(actions(case['grants'], path), set(expected))
                seen |= {frozenset(actions(case['grants'], c)) for c in CASES['registered']}
        self.assertEqual(len(seen - {frozenset()}), 7, 'all seven nonempty combinations have a case')

    def test_rejected_grants(self):
        for grant in CASES['rejected']:
            with self.subTest(grant), self.assertRaises(ValueError):
                parse(grant)

    def test_delegation(self):
        for case in CASES['delegation']:
            with self.subTest(case['name']):
                self.assertEqual(intersect(case['person'], case['request']), set(map(parse, case['receives'])))

    def test_write_only_answers_fit_the_http_description(self):
        for case in CASES['write_only']:
            with self.subTest(case['request'], stored=case['stored']):
                operation = OPERATIONS[case['operation']]
                for status in case['status']:
                    response = resolve(operation['responses'][str(status)])
                    headers = response.get('headers', {})
                    self.assertEqual(case.get('location', False), 'Location' in headers)
                    if case.get('etag'):
                        self.assertIn('ETag', headers)
                    if 'outcome' in case:
                        schema = resolve(response['content']['application/json']['schema'])
                        self.assertIn(case['outcome'], schema['properties']['outcome']['enum'])

    def test_every_write_describes_its_preconditions(self):
        # SPS-CORE-018 marks the writes. So one that loses its SPS-CRUD-034 citation fails too.
        writes = {name: op for name, op in OPERATIONS.items() if 'SPS-CORE-018' in op.get('x-sps-requirements', [])}
        self.assertTrue(writes)
        for name, operation in writes.items():
            with self.subTest(name):
                self.assertIn('SPS-CRUD-034', operation['x-sps-requirements'])
                self.assertIn('412', operation['responses'])
                headers = {p['name']: p for p in map(resolve, operation['parameters']) if p['in'] == 'header'}
                for header in ('If-Match', 'If-None-Match'):
                    self.assertIn(header, headers)
                    self.assertFalse(headers[header].get('required', False), f'{header} is optional')

    def test_a_context_the_caller_cannot_read_changes_no_answer(self):
        answers = {}
        for case in CASES['write_only']:
            answer = {k: v for k, v in case.items() if k not in ('request', 'stored')}
            key = (case['request'], 'inbox' in case['stored'])
            self.assertEqual(answers.setdefault(key, answer), answer, key)


if __name__ == '__main__':
    unittest.main()
