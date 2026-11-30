# TypeScript contract lowering (experimental)

Node >=22; TypeScript 5.8.3, Apache-2.0. No TypeScript code is executed. The compiler checks types, and a deliberately bounded lowering produces independent JSON Schema Draft 2020-12 object contracts. Runtime validation is the responsibility of the consumer.

```sh
npm install --ignore-scripts
npm test
npm run --silent generate > research.schema.json
node lower.mjs research.ts ResearchRequest ResearchResult
```

The output is a map from contract name to schema, not itself an object schema. The generated fixture is checked for byte equality by the Node suite. Import a named schema into Python with ExternalContract(name, schemas[name]).

## Supported surface and semantics

- Single trusted local .ts declaration file, interfaces and type aliases, no generic declarations, imports, merging, inheritance or executable statements. All files undergo compiler diagnostics; requested declarations and their reachable types are lowered.
- String, number (finite JSON number), boolean, null, string/number/boolean literals, unions (anyOf), nested object property signatures, optional properties, T[] and Array<T>, nonrecursive local references (inlined). Roots must be objects.
- Object contracts are closed (additionalProperties: false) deliberately; this is a wire-contract convention, stricter than structural assignability of TypeScript. Omission is distinct from null; explicit undefined is unsupported. No coercion or default values. Numeric wire values are JSON numbers, not a guarantee of IEEE-754 equivalence across runtimes.
- Explicit JSDoc refinements on declarations/properties: @integer, @minLength, @maxLength, @minItems, @maxItems, @minimum, @maximum, @exclusiveMinimum, @exclusiveMaximum, @multipleOf. Unknown tags, inappropriate/invalid values and overriding the same inherited keyword fail. Plain prose comments are not contract constraints and are not emitted.
- Other constructs are rejected rather than mapped to unconstrained schemas: any/unknown, explicit undefined, functions, recursive refs, generic/mapped/conditional/intersection types, tuples, index signatures, computed/readonly properties, external refs, and other modifiers. This is not a general-purpose TypeScript schema generator. Do not treat it as a sandbox for untrusted files.
- JSON Schema validity and validation are tested separately. Provider-specific strict structured-output subsets may not accept optional fields, const/anyOf or all refinements; the provider projection may differ from the authoritative schema. No live-provider compatibility has been claimed. Never relax runtime checks to satisfy a provider.

## Reproducibility

The only Node dependency is pinned exactly. A portable npm lock could not be generated offline (registry metadata absent); generate and commit it from a network-enabled runner before relying on npm ci. Locally used the already installed TypeScript 5.8.3, not a new package installation.
