#!/usr/bin/env python3
"""Check the grant and consent cases against a small model of the rules, and against OpenAPI.

Also check that OpenAPI describes the preconditions of every write (SPS-CRUD-034)."""
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
import yaml

ROOT = Path(__file__).resolve().parents[2]
CASES = yaml.safe_load((ROOT / 'examples/grants/cases.yaml').read_text())
REQUESTS = yaml.safe_load((ROOT / 'examples/grants/requests.yaml').read_text())
API = yaml.safe_load((ROOT / 'openapi/sempods-core.yaml').read_text())
API_URL = 'https://spec.example/openapi/sempods-core.yaml'
TYPE = 'https://schema.sempods.org/authorization/context-access'
NAMESPACE = 'https://example.org/alice/_system/contexts'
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


def delegable(case):
    """What the person can give of the named access, registered or not (SPS-GRANT-013, SPS-GRANT-033)."""
    return set(map(parse, case['names'])) if case['person'] == 'owner' else intersect(case['person'], case['names'])


def offered(case):
    """What a named consent shows (SPS-AUTH-079)."""
    registered = case.get('registered', REQUESTS['registered'])
    return {g for g in delegable(case) if g[0] == '/' or g[0] in registered}


def within(grants, holder):
    """Whether what a person or an application holds covers all of these grants. A delegation stays within
    what the person holds (SPS-GRANT-013, SPS-GRANT-015)."""
    return holder == 'owner' or all(any(covers(h, g) for h in map(parse, holder)) for g in grants)


def consent(case):
    """The answer and the grants after one consent (SPS-AUTH-077, 078, 081 and SPS-GRANT-014)."""
    held = set(map(parse, case['holds']))
    if 'approves_change' in case:
        return 'code' if held else 'consent_required', held
    if case['selects'] == 'refuse':
        return 'access_denied', held
    selected = set(map(parse, case['selects']))
    return 'code' if selected else 'consent_required', selected | held if 'names' in case else selected


def widens_administration(before, after):
    """SPS-AUTH-082. Several smaller reaches never add up to a wider one, because reach includes
    contexts that do not exist yet."""
    return any(g[1] == 'manage' and not any(covers(b, g) for b in before) for g in after)


def answer_returning(client, holds, names, prompt):
    """SPS-AUTH-010, SPS-AUTH-039, SPS-AUTH-040 and SPS-AUTH-085, for a person the pod remembers. It takes
    only what the application knows, so the answer tells it nothing about the person or the contexts."""
    if prompt != 'consent' and client != 'dyn' and within(map(parse, names), holds):
        return 'code'
    return 'consent_required' if prompt == 'none' else 'dialog'


def wire(grants):
    """The grants as authorization details, one object for each anchor (SPS-AUTH-083)."""
    anchors = {}
    for anchor, action, recursive in sorted(grants):
        anchors.setdefault(anchor, []).append(action + ('**' if recursive else ''))
    return [{'type': TYPE, 'identifier': NAMESPACE if a == '/' else f'{NAMESPACE}/{a}', 'actions': actions}
            for a, actions in anchors.items()]


def validator(name):
    registry = Registry().with_resource(API_URL, Resource.from_contents(API, default_specification=DRAFT202012))
    return Draft202012Validator({'$ref': f'{API_URL}#/components/schemas/{name}'}, registry=registry,
                                format_checker=FormatChecker(formats=['iri']))


def valid_anchor(identifier):
    """SPS-GRANT-005: the namespace of this pod, or a context IRI that SPS-CTX-010 and SPS-CTX-013 allow."""
    if identifier == NAMESPACE:
        return True
    path = identifier.removeprefix(NAMESPACE + '/')
    return path != identifier and not set(path) & set('%?#') and not set(path.split('/')) & {'', '.', '..', '_system'}


def valid_request(details):
    """SPS-AUTH-075. The schema knows neither the pod nor the rules for a context path."""
    return (validator('RequestedContextAccess').is_valid(details)
            and all(valid_anchor(d['identifier']) for d in details))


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


class NamedAccessCases(unittest.TestCase):
    def test_request_values(self):
        for case in REQUESTS['accepted']:
            with self.subTest(case['name']):
                self.assertTrue(valid_request(case['details']))
        for case in REQUESTS['refused']:
            with self.subTest(case['name']):
                self.assertFalse(valid_request(case['details']))

    def test_consents(self):
        for case in REQUESTS['consents']:
            with self.subTest(case['name']):
                selected = set() if case.get('selects', 'refuse') == 'refuse' else set(map(parse, case['selects']))
                if 'names' in case:
                    self.assertTrue(valid_request(wire(map(parse, case['names']))))
                    offers = offered(case)
                    self.assertEqual(offers, set(map(parse, case['offers'])))
                    self.assertTrue(all(any(covers(o, s) for o in offers) for s in selected), 'SPS-AUTH-076')
                answer, after = consent(case)
                self.assertEqual(answer, case['answer'])
                self.assertEqual(after, set(map(parse, case['after'])))
                before = set(map(parse, case['holds']))
                self.assertTrue(within(before | after, case['person']), 'more than the person holds')
                if 'approves_change' in case:
                    self.assertIn('manage', actions(case['after'], case['approves_change']))
                self.assertEqual(widens_administration(before, after), case['ends_earlier'])
                validator('CurrentContextAccess').validate(wire(after))

    def test_returning_applications(self):
        answers = {}
        for case in REQUESTS['returning']:
            with self.subTest(case['name']):
                self.assertTrue(within(map(parse, case['holds']), case['person']), 'more than the person holds')
                known = case['client'], tuple(case['holds']), tuple(case['names']), case['prompt']
                self.assertEqual(answer_returning(*known), case['answer'])
                self.assertEqual(answers.setdefault(known, case['answer']), case['answer'],
                                 'the answer tells the application something about the person')
        self.assertLess(len(answers), len(REQUESTS['returning']), 'some cases differ only in the person')

    def test_openapi_examples(self):
        parameters = {p['name']: p for p in map(resolve, OPERATIONS['authorize']['parameters'])}
        requests = parameters['authorization_details']['content']['application/json']['examples']
        for name, example in requests.items():
            with self.subTest(name):
                self.assertTrue(valid_request(example['value']))
        body = OPERATIONS['token']['responses']['200']['content']['application/json']
        for name, example in body['examples'].items():
            with self.subTest(name):
                validator('TokenResponse').validate(example['value'])
        partial = next(c for c in REQUESTS['consents'] if c['name'] == 'The person administers only a part of the pod')
        self.assertEqual(body['examples']['currentGrants']['value']['authorization_details'], wire(consent(partial)[1]))
        metadata = resolve(OPERATIONS['authorizationServerMetadata']['responses']['200'])['content']['application/json']
        validator('AuthorizationServerMetadata').validate(metadata['example'])
        self.assertIn(TYPE, metadata['example']['authorization_details_types_supported'])


if __name__ == '__main__':
    unittest.main()
