import ts from 'typescript';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const DIALECT = 'https://json-schema.org/draft/2020-12/schema';
const primitives = new Map([
  [ts.SyntaxKind.StringKeyword, 'string'],
  [ts.SyntaxKind.NumberKeyword, 'number'],
  [ts.SyntaxKind.BooleanKeyword, 'boolean'],
]);
const constraints = new Map([
  ['minLength', 'string'], ['maxLength', 'string'],
  ['minItems', 'array'], ['maxItems', 'array'],
  ['minimum', 'number'], ['maximum', 'number'],
  ['exclusiveMinimum', 'number'], ['exclusiveMaximum', 'number'],
  ['multipleOf', 'number'],
]);

// The supported language is a deliberately narrow, JSON-valued TS declaration subset.
export function lowerContracts(path, names) {
  const file = resolve(path);
  if (names.length === 0 || new Set(names).size !== names.length) {
    throw new Error('Specify one or more unique contract names');
  }
  const program = ts.createProgram([file], {
    strict: true, exactOptionalPropertyTypes: true, noEmit: true, types: [], skipLibCheck: true,
  });
  const diagnostics = ts.getPreEmitDiagnostics(program);
  if (diagnostics.length) {
    throw new Error(ts.formatDiagnosticsWithColorAndContext(diagnostics, {
      getCanonicalFileName: x => x, getCurrentDirectory: () => process.cwd(), getNewLine: () => '\n',
    }));
  }
  const source = program.getSourceFile(file);
  if (!source) throw new Error(`Source not found: ${file}`);
  if (source.isDeclarationFile) throw new Error('Use a .ts source file, not a .d.ts file');
  const declarations = new Map();
  const active = new Set();
  const cache = new Map();

  function fail(node, message) {
    const { line, character } = source.getLineAndCharacterOfPosition(node.getStart(source));
    throw new Error(`${file}:${line + 1}:${character + 1}: ${message}`);
  }

  for (const node of source.statements) {
    if (!ts.isInterfaceDeclaration(node) && !ts.isTypeAliasDeclaration(node)) {
      fail(node, 'Only interface and type declarations are supported (no imports or executable code)');
    }
    if (node.typeParameters?.length || node.heritageClauses?.length ||
        node.modifiers?.some(m => m.kind !== ts.SyntaxKind.ExportKeyword)) {
      fail(node, 'Generics, inheritance and modifiers other than export are unsupported');
    }
    if (declarations.has(node.name.text)) fail(node, 'Declaration merging is unsupported');
    declarations.set(node.name.text, node);
  }

  function refine(node, schema) {
    const result = { ...schema };
    const seen = new Set();
    for (const tag of ts.getJSDocTags(node)) {
      const key = tag.tagName.text;
      if (seen.has(key) || Object.hasOwn(result, key)) fail(tag, `Duplicate or overriding @${key}`);
      seen.add(key);
      const text = typeof tag.comment === 'string' ? tag.comment.trim() : '';
      if (key === 'integer') {
        if (text || result.type !== 'number') fail(tag, '@integer requires number and no argument');
        result.type = 'integer';
        continue;
      }
      const expected = constraints.get(key);
      if (!expected) fail(tag, `Unsupported JSDoc tag @${key}`);
      if (result.type !== expected && !(expected === 'number' && result.type === 'integer')) {
        fail(tag, `@${key} requires ${expected}`);
      }
      if (!/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(text)) fail(tag, `Invalid @${key} number`);
      const value = Number(text);
      if (!Number.isFinite(value) || (expected !== 'number' && (!Number.isSafeInteger(value) || value < 0)) ||
          (key === 'multipleOf' && value <= 0)) fail(tag, `Invalid @${key} value`);
      result[key] = value;
    }
    return result;
  }

  function object(members) {
    const properties = Object.create(null);
    const required = [];
    for (const member of members) {
      if (!ts.isPropertySignature(member) || !member.type || member.modifiers?.length ||
          (!ts.isIdentifier(member.name) && !ts.isStringLiteral(member.name))) {
        fail(member, 'Only explicitly typed identifier/string properties are supported');
      }
      const name = member.name.text;
      if (Object.hasOwn(properties, name)) fail(member, 'Duplicate property');
      properties[name] = refine(member, lower(member.type));
      if (!member.questionToken) required.push(name);
    }
    return { type: 'object', properties, required, additionalProperties: false };
  }

  function named(name, at) {
    if (active.has(name)) fail(at, `Recursive reference to ${name} is unsupported`);
    if (cache.has(name)) return cache.get(name);
    const declaration = declarations.get(name);
    if (!declaration) fail(at, `Unsupported reference ${name}; use a local nongeneric declaration`);
    active.add(name);
    const schema = refine(declaration, ts.isInterfaceDeclaration(declaration)
      ? object(declaration.members) : lower(declaration.type));
    active.delete(name);
    cache.set(name, schema);
    return schema;
  }

  function literal(node) {
    if (node.kind === ts.SyntaxKind.NullKeyword) return { type: 'null' };
    if (node.kind === ts.SyntaxKind.TrueKeyword) return { const: true };
    if (node.kind === ts.SyntaxKind.FalseKeyword) return { const: false };
    if (ts.isStringLiteral(node)) return { const: node.text };
    const value = ts.isNumericLiteral(node) ? Number(node.text)
      : ts.isPrefixUnaryExpression(node) && node.operator === ts.SyntaxKind.MinusToken && ts.isNumericLiteral(node.operand)
        ? -Number(node.operand.text) : NaN;
    if (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value))) {
      fail(node, 'Unsupported or non-safe numeric literal');
    }
    return { const: value };
  }

  function lower(node) {
    if (primitives.has(node.kind)) return { type: primitives.get(node.kind) };
    if (ts.isLiteralTypeNode(node)) return literal(node.literal);
    if (ts.isParenthesizedTypeNode(node)) return lower(node.type);
    if (ts.isArrayTypeNode(node)) return { type: 'array', items: lower(node.elementType) };
    if (ts.isUnionTypeNode(node)) return { anyOf: node.types.map(lower) };
    if (ts.isTypeLiteralNode(node)) return object(node.members);
    if (ts.isTypeReferenceNode(node) && ts.isIdentifier(node.typeName)) {
      const name = node.typeName.text;
      if (!declarations.has(name) && name === 'Array' && node.typeArguments?.length === 1) {
        return { type: 'array', items: lower(node.typeArguments[0]) };
      }
      if (!node.typeArguments?.length) return named(name, node);
    }
    fail(node, `Unsupported type syntax: ${ts.SyntaxKind[node.kind]}`);
  }

  const result = Object.create(null);
  for (const name of names) {
    const declaration = declarations.get(name);
    if (!declaration) throw new Error(`Unknown contract: ${name}`);
    const schema = named(name, declaration);
    if (schema.type !== 'object') fail(declaration, 'Contract root must be an object');
    result[name] = { $schema: DIALECT, ...schema };
  }
  return result;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const [, , file, ...names] = process.argv;
    if (!file) throw new Error('Usage: node lower.mjs <source.ts> <Type> [Type...]');
    process.stdout.write(`${JSON.stringify(lowerContracts(file, names), null, 2)}\n`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
