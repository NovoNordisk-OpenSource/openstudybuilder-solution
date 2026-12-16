import { test } from 'node:test'
import assert from 'node:assert/strict'

import {
  createContract,
  loadSpec,
  resolveSpecPath,
} from '../shared/openapiContract.mjs'

// Unit tests for the request side of the contract check, which the smoke
// suite runs over every request the frontend sends in demo mode.

const spec = {
  paths: {
    '/things': {
      get: {
        parameters: [
          { name: 'page_size', in: 'query', schema: { type: 'integer' } },
          {
            name: 'status',
            in: 'query',
            schema: { enum: ['Draft', 'Final'], type: 'string' },
          },
          {
            name: 'uids',
            in: 'query',
            schema: {
              anyOf: [
                { type: 'array', items: { type: 'string' } },
                { type: 'null' },
              ],
            },
          },
          {
            name: 'library_name',
            in: 'query',
            required: true,
            schema: { type: 'string' },
          },
        ],
      },
      post: {
        requestBody: {
          required: true,
          content: {
            'application/json': {
              schema: { $ref: '#/components/schemas/ThingInput' },
            },
          },
        },
      },
    },
    '/things/list': { get: {} },
    '/things/{uid}': {
      patch: {
        requestBody: {
          content: {
            'application/json': {
              schema: { $ref: '#/components/schemas/ThingEdit' },
            },
          },
        },
      },
    },
    '/things/{uid}/approvals': { post: {} },
    '/things/{uid}/extras': {
      post: {
        requestBody: {
          content: {
            'application/json': {
              schema: { $ref: '#/components/schemas/Open' },
            },
          },
        },
      },
    },
  },
  components: {
    schemas: {
      ThingInput: {
        type: 'object',
        required: ['name'],
        properties: {
          name: { type: 'string' },
          kind: { type: 'string', enum: ['a', 'b'] },
          note: { anyOf: [{ type: 'string' }, { type: 'null' }] },
          parts: {
            type: 'array',
            items: { $ref: '#/components/schemas/Part' },
          },
          owner: {
            anyOf: [{ $ref: '#/components/schemas/Part' }, { type: 'null' }],
          },
        },
      },
      ThingEdit: {
        allOf: [
          { $ref: '#/components/schemas/Part' },
          {
            type: 'object',
            properties: { change_description: { type: 'string' } },
          },
        ],
      },
      Part: { type: 'object', properties: { uid: { type: 'string' } } },
      Open: {
        type: 'object',
        properties: { uid: { type: 'string' } },
        additionalProperties: true,
      },
    },
  },
}

const { validateRequest } = createContract(spec)

const get = (path, query = []) => ({
  method: 'GET',
  path,
  query,
  bodyKind: 'none',
  body: null,
})
const send = (method, path, body) => ({
  method,
  path,
  query: [],
  bodyKind: 'json',
  body,
})
const rules = (entry) =>
  validateRequest(entry).map((v) => `${v.rule} ${v.pointer}`)

test('a conforming body produces no violations', () => {
  const body = {
    name: 'x',
    kind: 'a',
    note: null,
    parts: [{ uid: 'P1' }],
    owner: { uid: 'U' },
  }
  assert.deepEqual(rules(send('POST', '/things', body)), [])
})

test('an undeclared body property is reported as unknown', () => {
  assert.deepEqual(
    rules(send('POST', '/things', { name: 'x', nmae: 'typo' })),
    ['unknown-property $.nmae']
  )
})

test('unknown properties are found inside arrays and nullable refs', () => {
  const body = {
    name: 'x',
    parts: [{ uid: 'P1', extra: 1 }],
    owner: { uid: 'U', stale: true },
  }
  assert.deepEqual(rules(send('POST', '/things', body)), [
    'unknown-property $.parts[*].extra',
    'unknown-property $.owner.stale',
  ])
})

test('a missing required property is reported', () => {
  assert.deepEqual(rules(send('POST', '/things', { kind: 'a' })), [
    'required $.name',
  ])
})

test('a value outside the enum is reported', () => {
  assert.deepEqual(rules(send('POST', '/things', { name: 'x', kind: 'c' })), [
    'enum $.kind',
  ])
})

test('a number sent as a string is reported', () => {
  const contract = createContract({
    paths: {
      '/values': {
        post: {
          requestBody: {
            content: {
              'application/json': {
                schema: {
                  type: 'object',
                  properties: { value: { type: 'number' } },
                },
              },
            },
          },
        },
      },
    },
  })
  const violations = contract.validateRequest(
    send('POST', '/values', { value: '12.5' })
  )
  assert.deepEqual(
    violations.map((v) => `${v.rule} ${v.pointer} ${v.message}`),
    ['type $.value expected type number, got string']
  )
  assert.deepEqual(
    contract.validateRequest(send('POST', '/values', { value: 12.5 })),
    []
  )
})

test('null on a non-nullable field is reported', () => {
  assert.deepEqual(rules(send('POST', '/things', { name: null })), [
    'null $.name',
  ])
})

test('allOf merges declared properties before flagging unknown ones', () => {
  assert.deepEqual(
    rules(send('PATCH', '/things/T1', { uid: 'T1', change_description: 'c' })),
    []
  )
  assert.deepEqual(
    rules(send('PATCH', '/things/T1', { uid: 'T1', other: 1 })),
    ['unknown-property $.other']
  )
})

test('a schema with additionalProperties accepts extra fields', () => {
  assert.deepEqual(
    rules(send('POST', '/things/T1/extras', { uid: 'T1', anything: 1 })),
    []
  )
})

test('a required JSON body that is absent is reported', () => {
  assert.deepEqual(rules({ ...get('/things'), method: 'POST' }), [
    'missing-body $',
  ])
})

test('a body sent to an operation without one is reported, an empty one is not', () => {
  assert.deepEqual(
    rules(send('POST', '/things/T1/approvals', { reason: 'x' })),
    ['unexpected-body $']
  )
  assert.deepEqual(rules(send('POST', '/things/T1/approvals', {})), [])
})

test('an unknown path is reported as an unknown operation', () => {
  assert.deepEqual(rules(get('/thingz')), ['unknown-operation '])
  assert.deepEqual(rules(send('DELETE', '/things/list', null)), [
    'unknown-operation ',
  ])
})

test('literal path segments match before path parameters', () => {
  const [violation] = validateRequest(send('POST', '/things/list', { a: 1 }))
  assert.equal(violation.rule, 'unknown-operation')
  assert.deepEqual(rules(get('/things/list')), [])
})

test('query parameters are checked for name, type, enum and presence', () => {
  const lib = ['library_name', 'Sponsor']
  assert.deepEqual(
    rules(get('/things', [lib, ['page_size', '10'], ['status', 'Draft']])),
    []
  )
  assert.deepEqual(rules(get('/things', [lib, ['page_sise', '10']])), [
    'unknown-query-param ?page_sise',
  ])
  assert.deepEqual(rules(get('/things', [lib, ['page_size', 'ten']])), [
    'query-param-type ?page_size',
  ])
  assert.deepEqual(rules(get('/things', [lib, ['status', 'Retired']])), [
    'query-param-type ?status',
  ])
  assert.deepEqual(rules(get('/things', [])), [
    'missing-query-param ?library_name',
  ])
})

test('array query parameters accept repeated keys but not axios bracket names', () => {
  const lib = ['library_name', 'Sponsor']
  assert.deepEqual(
    rules(get('/things', [lib, ['uids', 'A'], ['uids', 'B']])),
    []
  )
  assert.deepEqual(rules(get('/things', [lib, ['uids[]', 'A']])), [
    'unknown-query-param ?uids[]',
  ])
})

test('the real spec loads and matches a known operation', () => {
  const real = createContract(loadSpec(resolveSpecPath()))
  const op = real.findOp('GET', '/studies/Study_000001')
  assert.equal(op?.template, '/studies/{study_uid}')
})
