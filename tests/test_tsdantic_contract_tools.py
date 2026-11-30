from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from pydantic_ai import Agent, RunContext, UsageLimits
from pydantic_ai.contract_tools import contract_tool
from pydantic_ai.external_contracts import ExternalContract
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.profiles.openai import OpenAIJsonSchemaTransformer

SCHEMAS = json.loads((Path(__file__).parents[1] / 'typescript-contracts' / 'research.schema.json').read_text())
REQUEST = ExternalContract('ResearchRequest', SCHEMAS['ResearchRequest'])
RESULT = ExternalContract('ResearchResult', SCHEMAS['ResearchResult'])
VALID = {'findings': [{'claim': 'a', 'evidence': 'b', 'confidence': 0.5}], 'unresolved': [], 'status': 'partial'}


def tool_returns(messages: list[ModelMessage]) -> list[ToolReturnPart]:
    return [
        part
        for message in messages
        if isinstance(message, ModelRequest)
        for part in message.parts
        if isinstance(part, ToolReturnPart)
    ]


@pytest.mark.parametrize('value', [b'bytes', (1, 2), {1: 'not a string key'}, object(), float('inf')])
def test_external_boundary_rejects_non_json_values(value: object) -> None:
    contract = ExternalContract('Open', {'type': 'object'})
    with pytest.raises(ValidationError):
        contract.validate({'payload': value})


def test_provider_projection_preserves_optional_and_original_contract() -> None:
    # Offline check of the actual OpenAI-compatible provider schema transformer.
    auto = OpenAIJsonSchemaTransformer(REQUEST.schema)
    auto.walk()
    assert not auto.is_strict_compatible
    projected = OpenAIJsonSchemaTransformer(REQUEST.schema, strict=False).walk()
    assert projected['required'] == ['question']
    assert projected['properties']['question']['minLength'] == 1
    assert REQUEST.schema == SCHEMAS['ResearchRequest']
    assert REQUEST.validate({'question': 'x'}) == {'question': 'x'}
    with pytest.raises(ValidationError):
        REQUEST.validate({'question': ''})


def test_two_agents_exchange_generated_contracts_and_retry_bad_request() -> None:
    received: list[dict[str, Any]] = []

    def worker_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        prompt = next(
            part.content
            for message in messages
            if isinstance(message, ModelRequest)
            for part in message.parts
            if isinstance(part, UserPromptPart)
        )
        assert isinstance(prompt, str)
        received.append(json.loads(prompt))
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, VALID)])

    worker = Agent(FunctionModel(worker_model, model_name='worker-test'), output_type=RESULT.output_type)

    async def delegate(ctx: RunContext[object], payload: dict[str, Any]) -> object:
        result = await worker.run(json.dumps(payload), usage=ctx.usage, usage_limits=ctx.usage_limits)
        return result.output

    def principal_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        returns = tool_returns(messages)
        if not returns:
            tool = info.function_tools[0]
            assert tool.parameters_json_schema['properties']['question']['minLength'] == 1
            return ModelResponse(parts=[ToolCallPart(tool.name, {'question': ''})])
        if len(returns) == 1:
            assert returns[-1].outcome == 'retried'
            return ModelResponse(parts=[ToolCallPart('research', {'question': 'x'})])
        assert returns[-1].outcome == 'success'
        assert returns[-1].content == VALID
        return ModelResponse(parts=[TextPart('Integrated')])

    principal = Agent(
        FunctionModel(principal_model, model_name='principal-test'),
        tools=[contract_tool('research', REQUEST, RESULT, delegate)],
    )
    result = principal.run_sync('Investigate x', usage_limits=UsageLimits(request_limit=8))
    assert result.output == 'Integrated'
    assert received == [{'question': 'x'}]


@pytest.mark.parametrize('through_agent', [False, True])
def test_invalid_delegate_result_is_never_successful(through_agent: bool) -> None:
    invalid: dict[str, Any] = {'findings': [], 'unresolved': [], 'status': 'invalid'}

    def worker_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, invalid)])

    worker = Agent(FunctionModel(worker_model), output_type=RESULT.output_type, retries={'output': 0})

    async def delegate(ctx: RunContext[object], payload: dict[str, Any]) -> object:
        if through_agent:
            return (await worker.run(json.dumps(payload), usage=ctx.usage)).output
        return invalid

    def principal_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        returns = tool_returns(messages)
        if not returns:
            return ModelResponse(parts=[ToolCallPart(info.function_tools[0].name, {'question': 'x'})])
        assert returns[-1].outcome == 'failed'
        assert isinstance(returns[-1].content, str)
        assert 'valid' in returns[-1].content
        return ModelResponse(parts=[TextPart('Rejected')])

    principal = Agent(FunctionModel(principal_model), tools=[contract_tool('research', REQUEST, RESULT, delegate)])
    assert principal.run_sync('Investigate x').output == 'Rejected'
