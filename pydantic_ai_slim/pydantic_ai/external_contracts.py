"""Language-neutral object contracts for TSdantic's external agent boundaries."""

from __future__ import annotations

from copy import deepcopy

from pydantic import JsonValue, TypeAdapter
from pydantic.json_schema import JsonSchemaValue

from .output import StructuredDict

__all__ = ('ExternalContract',)

_JSON_VALUE = TypeAdapter(JsonValue)


class ExternalContract:
    """An external JSON Schema object with mandatory runtime validation.

    The original schema is kept separately from the provider-facing projection.
    Use output_type for Agent output and validate for application inputs. The
    initial contract surface supports object roots and the same schema semantics
    as StructuredDict(validate=True), including its documented limitations.
    """

    def __init__(self, name: str, schema: JsonSchemaValue, *, description: str | None = None) -> None:
        if not name:
            raise ValueError('Contract name must not be empty')
        if schema.get('type') != 'object':
            raise ValueError('External contract schema must have an object root')

        self.name = name
        self._schema = deepcopy(schema)
        self._output_type = StructuredDict(deepcopy(self._schema), name=name, description=description, validate=True)
        self._adapter = TypeAdapter(self._output_type)

    @property
    def schema(self) -> JsonSchemaValue:
        """Return a defensive copy of the original, authoritative schema."""
        return deepcopy(self._schema)

    @property
    def output_type(self) -> type[JsonSchemaValue]:
        """Return the native Pydantic AI structured output type."""
        return self._output_type

    def validate(self, value: object) -> JsonSchemaValue:
        """Validate an application boundary without coercing values."""
        # Do not let an unconstrained schema property admit arbitrary Python objects.
        json_value = _JSON_VALUE.validate_python(value, strict=True)
        return self._adapter.validate_python(json_value, strict=True)

    def validate_json(self, value: str | bytes | bytearray) -> JsonSchemaValue:
        """Parse and validate a JSON object without coercing values."""
        return self._adapter.validate_json(value, strict=True)
