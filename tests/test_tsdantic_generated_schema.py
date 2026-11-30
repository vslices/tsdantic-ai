from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

SCHEMAS = json.loads((Path(__file__).parents[1] / 'typescript-contracts' / 'research.schema.json').read_text())


@pytest.mark.parametrize('name', ['ResearchRequest', 'ResearchResult'])
def test_generated_schema_is_valid(name: str) -> None:
    Draft202012Validator.check_schema(SCHEMAS[name])


@pytest.mark.parametrize(
    'value',
    [{'question': 'What happened?'}, {'question': 'What happened?', 'mode': 'brief'}],
)
def test_generated_request_accepts(value: object) -> None:
    Draft202012Validator(SCHEMAS['ResearchRequest']).validate(value)  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.parametrize(
    'value',
    [
        {},
        {'question': ''},
        {'question': 1},
        {'question': 'x', 'mode': None},
        {'question': 'x', 'mode': 'other'},
        {'question': 'x', 'extra': True},
    ],
)
def test_generated_request_rejects(value: object) -> None:
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMAS['ResearchRequest']).validate(value)  # pyright: ignore[reportUnknownMemberType]


def test_generated_result_accepts() -> None:
    value: dict[str, object] = {
        'findings': [{'claim': 'a', 'evidence': 'b', 'confidence': 0.5}],
        'unresolved': [],
        'status': 'partial',
    }
    Draft202012Validator(SCHEMAS['ResearchResult']).validate(value)  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.parametrize(
    'value',
    [
        {'findings': [], 'unresolved': [], 'status': 'other'},
        {'findings': [{'claim': '', 'evidence': 'b', 'confidence': 0.5}], 'unresolved': [], 'status': 'complete'},
        {'findings': [{'claim': 'a', 'evidence': 'b', 'confidence': 1.5}], 'unresolved': [], 'status': 'complete'},
        {'findings': [{'claim': 'a', 'evidence': 'b', 'confidence': True}], 'unresolved': [], 'status': 'complete'},
        {
            'findings': [{'claim': 'a', 'evidence': 'b', 'confidence': 0.5, 'extra': 1}],
            'unresolved': [],
            'status': 'complete',
        },
        {'findings': [], 'unresolved': [1], 'status': 'partial'},
    ],
)
def test_generated_result_rejects(value: object) -> None:
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMAS['ResearchResult']).validate(value)  # pyright: ignore[reportUnknownMemberType]
