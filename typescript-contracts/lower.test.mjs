import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { lowerContracts } from './lower.mjs';

function compile(source, names = ['Contract']) {
  const directory = mkdtempSync(join(tmpdir(), 'tsdantic-'));
  try {
    const path = join(directory, 'contract.ts');
    writeFileSync(path, source);
    return JSON.parse(JSON.stringify(lowerContracts(path, names)));
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}

test('research fixture is deterministic', () => {
  const path = fileURLToPath(new URL('./research.ts', import.meta.url));
  const actual = JSON.stringify(lowerContracts(path, ['ResearchRequest', 'ResearchResult']), null, 2) + '\n';
  assert.equal(actual, readFileSync(new URL('./research.schema.json', import.meta.url), 'utf8'));
});

test('primitive, union, literals, object, array, reference and optional', () => {
  const { Contract: schema } = compile(`
    type Choice = 'x' | -2 | true | null;
    interface Part { flag: boolean; score: number; label: string }
    export type Contract = { part: Part; choices?: Array<Choice>; nested: { values: number[] } };
  `);
  assert.deepEqual(schema.required, ['part', 'nested']);
  assert.deepEqual(schema.properties.choices.items.anyOf, [
    { const: 'x' }, { const: -2 }, { const: true }, { type: 'null' },
  ]);
  assert.deepEqual(schema.properties.part.properties, {
    flag: { type: 'boolean' }, score: { type: 'number' }, label: { type: 'string' },
  });
  assert.equal(schema.properties.part.additionalProperties, false);
  assert.deepEqual(schema.properties.nested.properties.values, { type: 'array', items: { type: 'number' } });
});

test('explicit numeric and array refinements survive named references', () => {
  const { Contract: schema } = compile(`
    /** @integer @minimum 1 */
    type Count = number;
    export interface Contract {
      /** @maximum 10 */
      count: Count;
      /** @minItems 1 @maxItems 2 */
      values: string[];
    }
  `);
  assert.deepEqual(schema.properties.count, { type: 'integer', minimum: 1, maximum: 10 });
  assert.deepEqual(schema.properties.values, { type: 'array', items: { type: 'string' }, minItems: 1, maxItems: 2 });
});

const unsupported = [
  ['any', 'interface Contract { x: any }', /Unsupported type syntax/],
  ['unknown', 'interface Contract { x: unknown }', /Unsupported type syntax/],
  ['undefined', 'interface Contract { x: string | undefined }', /Unsupported type syntax/],
  ['function', 'interface Contract { x: () => number }', /Unsupported type syntax/],
  ['method', 'interface Contract { x(): number }', /explicitly typed/],
  ['generic', 'interface Contract<T> { x: T }', /Generics/],
  ['inheritance', 'interface A { x: string } interface Contract extends A {}', /inheritance/],
  ['index signature', 'interface Contract { [x: string]: number }', /explicitly typed/],
  ['tuple', 'interface Contract { x: [string, number] }', /Unsupported type syntax/],
  ['intersection', 'type Contract = { a: string } & { b: number }', /Unsupported type syntax/],
  ['recursive', 'interface Contract { children: Contract[] }', /Recursive reference/],
  ['scalar root', 'type Contract = string', /root must be an object/],
  ['invalid reference', 'interface Contract { x: Missing }', /Cannot find name/],
  ['unknown tag', '/** @unsupported x */\ninterface Contract { x: string }', /Unsupported JSDoc/],
  ['invalid constraint', 'interface Contract {\n/** @minLength -1 */\nx: string\n}', /Invalid @minLength/],
  ['incompatible constraint', 'interface Contract {\n/** @minimum 1 */\nx: string\n}', /requires number/],
  ['overriding constraint', '/** @minimum 10 */\ntype N = number;\ninterface Contract {\n/** @minimum 1 */\nx: N\n}', /overriding/],
  ['merging', 'interface Contract { x: string } interface Contract { y: number }', /Declaration merging/],
  ['executable source', 'const x = 1; interface Contract { x: number }', /Only interface and type/],
];
for (const [name, source, error] of unsupported) {
  test(`reject ${name}`, () => assert.throws(() => compile(source), error));
}
