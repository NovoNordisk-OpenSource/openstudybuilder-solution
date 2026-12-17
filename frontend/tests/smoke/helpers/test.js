import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { test as base, expect } from '@playwright/test'

import {
  createContract,
  loadSpec,
  resolveSpecPath,
} from '../../shared/openapiContract.mjs'

// Every smoke spec imports `test` from here instead of @playwright/test.
//
// The added auto fixture records every request the frontend sends through
// the demo backend (src/demo/mockBackend.js calls __demoRecordRequest) and,
// once the test body is done, checks each one against api/openapi.json:
// the operation exists, query parameters are declared and parse, and JSON
// bodies match the request schema without undeclared properties. Any
// violation not listed in request-contract-known-violations.json fails the
// test that caused it.

const KNOWN_VIOLATIONS_PATH = resolve(
  process.cwd(),
  'tests/smoke/request-contract-known-violations.json'
)

const violationKey = (v) =>
  `${v.method} ${v.pathTemplate} ${v.rule} ${v.pointer}`

// An entry without a pointer covers every pointer for that rule.
function matchesEntry(violation, entry) {
  return (
    entry.method === violation.method &&
    entry.pathTemplate === violation.pathTemplate &&
    entry.rule === violation.rule &&
    (entry.pointer === undefined || entry.pointer === violation.pointer)
  )
}

function formatViolations(violations, requestsByKey) {
  const lines = violations.map((v) => {
    const sent = requestsByKey.get(violationKey(v))
    const query = sent.query.length ? `?${new URLSearchParams(sent.query)}` : ''
    return (
      `  ${v.method} ${v.pathTemplate}\n` +
      `    ${v.rule} ${v.pointer}: ${v.message}\n` +
      `    sent: ${sent.method} ${sent.path}${query}`
    )
  })
  return (
    `${violations.length} request(s) did not match the OpenAPI spec:\n` +
    `${lines.join('\n')}\n` +
    'Fix the frontend, or, for a deliberate exception, add an entry with a ' +
    'reason to tests/smoke/request-contract-known-violations.json.'
  )
}

export const test = base.extend({
  requestContract: [
    // eslint-disable-next-line no-empty-pattern
    async ({}, use, workerInfo) => {
      const contract = createContract(loadSpec(resolveSpecPath()))
      const known = JSON.parse(readFileSync(KNOWN_VIOLATIONS_PATH, 'utf-8'))
      const matched = new Set()
      await use({ contract, known, matched })

      const unused = known.filter((_, i) => !matched.has(i))
      if (unused.length > 0 && workerInfo.config.workers === 1) {
        console.warn(
          `[request contract] ${unused.length} known violation(s) were not seen ` +
            '(expected when running a subset; otherwise remove them):\n' +
            unused
              .map(
                (e) =>
                  `  ${e.method} ${e.pathTemplate} ${e.rule} ${e.pointer ?? ''}`
              )
              .join('\n')
        )
      }
    },
    { scope: 'worker' },
  ],

  requestContractCheck: [
    async ({ page, requestContract }, use) => {
      const requests = []
      await page.exposeFunction('__demoRecordRequest', (entry) => {
        requests.push(entry)
      })
      await use(requests)

      const { contract, known, matched } = requestContract
      const unexpected = new Map()
      const requestsByKey = new Map()
      for (const request of requests) {
        for (const violation of contract.validateRequest(request)) {
          const index = known.findIndex((e) => matchesEntry(violation, e))
          if (index !== -1) {
            matched.add(index)
            continue
          }
          const key = violationKey(violation)
          if (!unexpected.has(key)) {
            unexpected.set(key, violation)
            requestsByKey.set(key, request)
          }
        }
      }
      expect(
        unexpected.size,
        formatViolations([...unexpected.values()], requestsByKey)
      ).toBe(0)
    },
    { auto: true },
  ],
})

export { expect }
