from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from pydantic_ai import Agent, UnexpectedModelBehavior
from pydantic_ai.external_contracts import ExternalContract
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel


def make_contract() -> ExternalContract:
    return ExternalContract(
        'Count',
        {
            'type': 'object',
            'properties': {'count': {'type': 'integer', 'minimum': 1}},
            'required': ['count'],
            'additionalProperties': False,
        },
    )


@pytest.mark.parametrize('value', [{}, {'count': '2'}, {'count': 0}, {'count': 2, 'extra': True}, []])
def test_external_contract_rejects_invalid_input(value: object) -> None:
    with pytest.raises(ValidationError):
        make_contract().validate(value)


def test_external_contract_valid_input_and_defensive_copy() -> None:
    schema = make_contract().schema
    contract = ExternalContract('Count', schema)
    schema['properties']['count']['minimum'] = 0
    contract.schema['properties']['count']['minimum'] = 0

    assert contract.validate({'count': 2}) == {'count': 2}
    assert contract.validate_json('{"count": 3}') == {'count': 3}
    with pytest.raises(ValidationError):
        contract.validate({'count': 0})
    with pytest.raises(ValidationError):
        contract.validate_json('{"count": "3"}')


def test_external_contract_configuration() -> None:
    with pytest.raises(ValueError, match='name'):
        ExternalContract('', {'type': 'object'})
    with pytest.raises(ValueError, match='object root'):
        ExternalContract('Scalar', {'type': 'string'})


def test_external_contract_agent_retries_invalid_output() -> None:
    attempts = 0

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        nonlocal attempts
        attempts += 1
        tool = info.output_tools[0]
        assert tool.parameters_json_schema['properties']['count']['minimum'] == 1
        return ModelResponse(parts=[ToolCallPart(tool.name, {'count': '2'} if attempts == 1 else {'count': 2})])

    agent = Agent(FunctionModel(respond), output_type=make_contract().output_type)
    assert agent.run_sync('Return a positive count').output == {'count': 2}
    assert attempts == 2


def test_external_contract_agent_rejects_invalid_final_output() -> None:
    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {'count': 0})])

    agent = Agent(FunctionModel(respond), output_type=make_contract().output_type, retries={'output': 0})
    with pytest.raises(UnexpectedModelBehavior):
        agent.run_sync('Return a positive count')


def test_native_python_output_unchanged() -> None:
    class PythonResult(BaseModel):
        count: int

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {'count': 2})])

    agent = Agent(FunctionModel(respond), output_type=PythonResult)
    assert agent.run_sync('Return a count').output == PythonResult(count=2)
