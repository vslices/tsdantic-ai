"""Opt-in tools whose application boundaries enforce external contracts."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from pydantic import ValidationError
from pydantic.json_schema import JsonSchemaValue

from .exceptions import ModelRetry, ToolFailed, UnexpectedModelBehavior
from .external_contracts import ExternalContract
from .tools import RunContext, Tool

__all__ = ('contract_tool',)

DepsT = TypeVar('DepsT')


def contract_tool(
    name: str,
    request: ExternalContract,
    response: ExternalContract,
    handler: Callable[[RunContext[DepsT], JsonSchemaValue], Awaitable[object]],
    *,
    description: str | None = None,
    sequential: bool = True,
) -> Tool[DepsT]:
    """Build a native Tool with explicit request and response validation.

    A malformed request is retriable without calling the handler. An incompatible
    handler result or an exhausted delegate output retry is a terminal tool failure,
    not a successful result. The handler owns agent selection, usage and cancellation.
    This wrapper does not implement a scheduler or grant any permissions.
    """

    async def invoke(ctx: RunContext[DepsT], /, **kwargs: Any) -> JsonSchemaValue:
        try:
            payload = request.validate(kwargs)
        except ValidationError as exc:
            details = exc.errors(include_url=False, include_input=False, include_context=False)
            raise ModelRetry(f'Request does not satisfy {request.name!r}: {details}') from exc

        try:
            result = await handler(ctx, payload)
            return response.validate(result)
        except (ValidationError, UnexpectedModelBehavior) as exc:
            raise ToolFailed(f'Delegate failed to produce a valid {response.name!r} result') from exc

    # from_schema advertises parameters but deliberately skips schema validation.
    # The wrapper above validates before invoking the handler and after its return.
    return Tool[DepsT].from_schema(
        invoke,
        name=name,
        description=description,
        json_schema=request.schema,
        takes_ctx=True,
        sequential=sequential,
    )
