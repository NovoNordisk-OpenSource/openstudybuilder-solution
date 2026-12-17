import { readFileSync } from 'node:fs'
import { resolve, isAbsolute } from 'node:path'

// Checks values against the API's OpenAPI spec, in both directions:
//
// - Responses: tests/fixtures/handlers-vs-spec.test.mjs checks that the
//   hand-tuned demo handlers return what the spec promises.
// - Requests: the smoke suite (tests/smoke/helpers/test.js) checks that what
//   the frontend sends matches what the spec accepts.
//
// The walker checks required props, type compatibility (including null),
// enum membership, allOf/anyOf/oneOf and $ref resolution. It skips numeric
// constraints and string formats. Request mode adds one rule the spec cannot
// express on its own: the API's Pydantic models ignore unknown fields
// silently, and almost no schema sets additionalProperties: false, so a body
// property the schema does not declare is reported as unknown.

const HTTP_METHODS = ['get', 'post', 'put', 'patch', 'delete']
const SUCCESS_CODES = ['200', '201', '202']
const MAX_DEPTH = 30

/* ----- spec loading ----- */

export function resolveSpecPath(root = process.cwd()) {
  const override = process.env.VITE_OPENAPI_SPEC?.trim()
  // The API's OpenAPI spec lives in the sibling api/ project of this monorepo.
  if (!override) return resolve(root, '../api/openapi.json')
  return isAbsolute(override) ? override : resolve(root, override)
}

export function loadSpec(specPath = resolveSpecPath()) {
  return JSON.parse(readFileSync(specPath, 'utf-8'))
}

/* ----- spec → operation index (mirrors mockBackend.compileOperations) ----- */

function templateToRegex(template) {
  const escaped = template.replaceAll(/[.+^${}()|[\]\\]/g, String.raw`\$&`)
  const withParams = escaped.replaceAll(/\\\{[^}]+\\\}/g, '[^/]+')
  return new RegExp(`^${withParams}$`)
}

function pickResponseSchema(operation) {
  const responses = operation.responses ?? {}
  for (const code of SUCCESS_CODES) {
    const json = responses[code]?.content?.['application/json']
    if (json?.schema) return json.schema
  }
  return null
}

function compileOps(spec) {
  const out = []
  for (const [template, item] of Object.entries(spec.paths ?? {})) {
    if (!item || typeof item !== 'object') continue
    for (const method of HTTP_METHODS) {
      const op = item[method]
      if (!op) continue
      out.push({
        method: method.toUpperCase(),
        template,
        regex: templateToRegex(template),
        paramCount: (template.match(/\{[^}]+\}/g) ?? []).length,
        responseSchema: pickResponseSchema(op),
        parameters: [...(item.parameters ?? []), ...(op.parameters ?? [])],
        requestBody: op.requestBody ?? null,
      })
    }
  }
  // Literal segments win over parameters: /studies/list before /studies/{uid}.
  out.sort(
    (a, b) =>
      a.paramCount - b.paramCount || b.template.length - a.template.length
  )
  return out
}

/* ----- schema walker ----- */

function jsonType(v) {
  if (v === null) return 'null'
  if (Array.isArray(v)) return 'array'
  if (typeof v === 'number') return Number.isInteger(v) ? 'integer' : 'number'
  return typeof v
}

function typeList(schema) {
  if (Array.isArray(schema.type)) return schema.type
  return schema.type ? [schema.type] : null
}

export function createContract(spec) {
  const componentSchemas = spec.components?.schemas ?? {}
  const ops = compileOps(spec)

  function findOp(method, path) {
    for (const op of ops) {
      if (op.method === method && op.regex.test(path)) return op
    }
    return null
  }

  function deref(schema) {
    let current = schema
    for (let i = 0; current?.$ref && i < MAX_DEPTH; i++) {
      current =
        componentSchemas[current.$ref.replace('#/components/schemas/', '')]
    }
    return current ?? null
  }

  // Property names an object schema declares, merged across allOf. `open`
  // means the schema accepts properties beyond those names.
  function declaredProperties(schema, depth = 0) {
    const s = deref(schema)
    if (!s || depth > MAX_DEPTH) return { names: new Set(), open: true }
    if (s.allOf) {
      const names = new Set()
      let open = false
      for (const part of s.allOf) {
        const sub = declaredProperties(part, depth + 1)
        for (const n of sub.names) names.add(n)
        open ||= sub.open
      }
      return { names, open }
    }
    if (s.anyOf || s.oneOf || !s.properties || s.patternProperties) {
      return { names: new Set(), open: true }
    }
    const extra = s.additionalProperties
    const open = extra === true || (typeof extra === 'object' && extra !== null)
    return { names: new Set(Object.keys(s.properties)), open }
  }

  function checkUnknownProperties(value, schema, path, errors) {
    const { names, open } = declaredProperties(schema)
    if (open) return
    for (const key of Object.keys(value)) {
      if (!names.has(key)) {
        errors.push({
          path: `${path}.${key}`,
          rule: 'unknown-property',
          msg: 'property not declared by the schema (the API drops it silently)',
        })
      }
    }
  }

  function validateRef(value, schema, path, errors, depth, opts) {
    const resolved = deref(schema)
    if (!resolved) {
      errors.push({
        path,
        rule: 'unresolved-ref',
        msg: `unresolved $ref ${schema.$ref}`,
      })
      return errors
    }
    return validate(value, resolved, path, errors, depth + 1, opts)
  }

  function isTopLevelTypeMismatch(trial, path) {
    return (
      trial.length === 1 &&
      trial[0].path === path &&
      (trial[0].rule === 'type' || trial[0].rule === 'null')
    )
  }

  function validateUnion(value, variants, path, errors, depth, opts) {
    const trials = []
    for (const v of variants) {
      const trial = []
      validate(value, v, path, trial, depth + 1, opts)
      if (trial.length === 0) return errors
      trials.push(trial)
    }
    // When only one variant has the right shape (the usual `X | None`), its
    // own errors say far more than "did not match any variant".
    const plausible = trials.filter((t) => !isTopLevelTypeMismatch(t, path))
    if (plausible.length === 1) {
      errors.push(...plausible[0])
      return errors
    }
    const best = trials.reduce((a, b) => (b.length < a.length ? b : a))
    errors.push({
      path,
      rule: 'union',
      msg: `did not match any of ${variants.length} variants (closest: ${best[0]?.msg ?? 'no detail'})`,
    })
    return errors
  }

  function validateNull(schema, path, errors) {
    const types = typeList(schema)
    const allowsNull = types?.includes('null') || schema.nullable === true
    if (!allowsNull)
      errors.push({
        path,
        rule: 'null',
        msg: `null not allowed (type ${schema.type})`,
      })
    return errors
  }

  function validateType(actual, schema, path, errors) {
    const expected = typeList(schema)
    if (!expected) return true
    let ok = expected.includes(actual)
    if (!ok && expected.includes('number') && actual === 'integer') ok = true
    if (!ok) {
      errors.push({
        path,
        rule: 'type',
        msg: `expected type ${expected.join('|')}, got ${actual}`,
      })
      return false
    }
    return true
  }

  // opts.strict: report undeclared object properties (request mode).
  // opts.skipUnknown: internal, set on allOf parts so the merged property
  // set is checked once by the allOf itself.
  function validate(
    value,
    schema,
    path = '$',
    errors = [],
    depth = 0,
    opts = {}
  ) {
    if (depth > MAX_DEPTH) return errors
    if (schema == null) return errors

    if (schema.$ref)
      return validateRef(value, schema, path, errors, depth, opts)

    if (schema.allOf) {
      for (const s of schema.allOf)
        validate(value, s, path, errors, depth + 1, {
          ...opts,
          skipUnknown: true,
        })
      if (opts.strict && !opts.skipUnknown && jsonType(value) === 'object')
        checkUnknownProperties(value, schema, path, errors)
      return errors
    }
    if (schema.anyOf || schema.oneOf) {
      return validateUnion(
        value,
        schema.anyOf || schema.oneOf,
        path,
        errors,
        depth,
        {
          ...opts,
          skipUnknown: false,
        }
      )
    }

    if (value === null) return validateNull(schema, path, errors)

    const actual = jsonType(value)
    if (!validateType(actual, schema, path, errors)) return errors

    if (Array.isArray(schema.enum) && !schema.enum.includes(value)) {
      errors.push({
        path,
        rule: 'enum',
        msg: `value ${JSON.stringify(value)} not in enum [${schema.enum.map((e) => JSON.stringify(e)).join(', ')}]`,
      })
      return errors
    }

    if (actual === 'object') {
      for (const req of schema.required ?? []) {
        if (!(req in value)) {
          errors.push({
            path: `${path}.${req}`,
            rule: 'required',
            msg: 'required property missing',
          })
        }
      }
      const childOpts = { ...opts, skipUnknown: false }
      if (schema.properties) {
        for (const [k, propSchema] of Object.entries(schema.properties)) {
          if (k in value) {
            validate(
              value[k],
              propSchema,
              `${path}.${k}`,
              errors,
              depth + 1,
              childOpts
            )
          }
        }
      }
      if (opts.strict && !opts.skipUnknown)
        checkUnknownProperties(value, schema, path, errors)
    }
    if (actual === 'array' && schema.items) {
      const childOpts = { ...opts, skipUnknown: false }
      for (let i = 0; i < value.length; i++) {
        validate(
          value[i],
          schema.items,
          `${path}[${i}]`,
          errors,
          depth + 1,
          childOpts
        )
      }
    }
    return errors
  }

  /* ----- query parameters ----- */

  const BOOLEAN_STRINGS = new Set([
    'true',
    'false',
    '1',
    '0',
    'yes',
    'no',
    'on',
    'off',
  ])

  // Does a raw query-string value parse into the schema the way FastAPI
  // would parse it?
  function queryValueMatches(raw, schema, depth = 0) {
    const s = deref(schema)
    if (!s || depth > MAX_DEPTH) return true
    if (s.allOf)
      return s.allOf.every((p) => queryValueMatches(raw, p, depth + 1))
    if (s.anyOf || s.oneOf)
      return (s.anyOf || s.oneOf).some((p) =>
        queryValueMatches(raw, p, depth + 1)
      )
    const types = typeList(s)
    if (Array.isArray(s.enum) && !s.enum.map(String).includes(raw)) return false
    if (!types) return true
    return types.some((t) => {
      if (t === 'string') return true
      if (t === 'integer') return /^-?\d+$/.test(raw)
      if (t === 'number')
        return raw.trim() !== '' && Number.isFinite(Number(raw))
      if (t === 'boolean') return BOOLEAN_STRINGS.has(raw.toLowerCase())
      return false // null, object: a value was sent where none parses
    })
  }

  function isArraySchema(schema, depth = 0) {
    const s = deref(schema)
    if (!s || depth > MAX_DEPTH) return null
    if (typeList(s)?.includes('array')) return s
    for (const p of s.anyOf || s.oneOf || s.allOf || []) {
      const found = isArraySchema(p, depth + 1)
      if (found) return found
    }
    return null
  }

  function checkQuery(op, query, out) {
    const declared = new Map(
      op.parameters.filter((p) => p.in === 'query').map((p) => [p.name, p])
    )
    const received = new Map()
    for (const [name, value] of query ?? []) {
      if (!received.has(name)) received.set(name, [])
      received.get(name).push(value)
    }
    for (const [name, values] of received) {
      const param = declared.get(name)
      if (!param) {
        out.push({
          rule: 'unknown-query-param',
          pointer: `?${name}`,
          message: `query parameter '${name}' is not declared (the API ignores it)`,
        })
        continue
      }
      const arraySchema = isArraySchema(param.schema)
      const itemSchema = arraySchema ? arraySchema.items : param.schema
      const toCheck = arraySchema ? values : values.slice(-1)
      for (const raw of toCheck) {
        if (!queryValueMatches(raw, itemSchema)) {
          out.push({
            rule: 'query-param-type',
            pointer: `?${name}`,
            message: `query parameter '${name}' = ${JSON.stringify(raw)} does not parse as the declared schema`,
          })
        }
      }
    }
    for (const [name, param] of declared) {
      if (param.required && !received.has(name)) {
        out.push({
          rule: 'missing-query-param',
          pointer: `?${name}`,
          message: `required query parameter '${name}' is missing`,
        })
      }
    }
  }

  /* ----- request body ----- */

  function isEmptyBody(body) {
    if (body == null || body === '') return true
    return jsonType(body) === 'object' && Object.keys(body).length === 0
  }

  function checkBody(op, entry, out) {
    if (entry.bodyKind !== 'json') return // multipart, blobs: not validated
    const content = op.requestBody?.content ?? {}
    const schema = content['application/json']?.schema
    if (!schema) {
      if (isEmptyBody(entry.body)) return
      out.push({
        rule: 'unexpected-body',
        pointer: '$',
        message: op.requestBody
          ? `JSON body sent, but the operation accepts ${Object.keys(content).join(', ')}`
          : 'JSON body sent to an operation that takes no body (the API ignores it)',
      })
      return
    }
    for (const e of validate(entry.body, schema, '$', [], 0, {
      strict: true,
    })) {
      out.push({ rule: e.rule, pointer: e.path, message: e.msg })
    }
  }

  function checkMissingBody(op, entry, out) {
    if (entry.bodyKind !== 'none') return
    const content = op.requestBody?.content ?? {}
    if (op.requestBody?.required && content['application/json']) {
      out.push({
        rule: 'missing-body',
        pointer: '$',
        message: 'required JSON body is missing',
      })
    }
  }

  // Array indices make known-violation entries brittle; report them as [*].
  const normalizePointer = (pointer) => pointer.replaceAll(/\[\d+\]/g, '[*]')

  // entry: { method, path, query: [[name, value], ...], bodyKind, body }
  // bodyKind: 'none' | 'json' | 'form-data' | 'other'
  function validateRequest(entry) {
    const op = findOp(entry.method, entry.path)
    if (!op) {
      return [
        {
          method: entry.method,
          pathTemplate: entry.path,
          rule: 'unknown-operation',
          pointer: '',
          message: `no ${entry.method} operation in the spec matches ${entry.path}`,
        },
      ]
    }
    const out = []
    checkQuery(op, entry.query, out)
    checkMissingBody(op, entry, out)
    checkBody(op, entry, out)
    return out.map((v) => ({
      method: op.method,
      pathTemplate: op.template,
      ...v,
      pointer: normalizePointer(v.pointer),
    }))
  }

  return { spec, ops, findOp, validate, validateRequest }
}
