# TSdantic decisions

- D001 (R00): reuse StructuredDict(validate=True) and TypeAdapter rather than reimplementing Pydantic AI's output lifecycle. Language-neutral JSON Schema Draft 2020-12 object contract; provider projection is not the runtime authority.
- D002 (R00): preserve upstream defaults, APIs, packages and license. Isolate fork additions. Tool.from_schema alone is not validated; any adapter must explicitly enforce the contract before invoking a worker.
- D003 (R00): restrict first TypeScript lowering to statically checked declaration syntax, official compiler API pinned to 5.8.3; fail closed for constructs not represented. Typia and ts-json-schema-generator remain candidates for expanded scope. See realizations/R00.md for evidence and rationale.
- D004 (R01): snapshot external schemas, never let caller mutation change the validation contract; reuse TypeAdapter for application inputs as well as native agent output. Limit initial root to object; use an explicit object envelope for scalar/array roots.
