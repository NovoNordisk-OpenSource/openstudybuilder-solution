#!/usr/bin/env node
/**
 * Generate a locale's API field labels (api.fields in src/locales/<lang>/api.json)
 * from the English keys, so they follow every regeneration of en/api.json
 * (node scripts/updateApiFields.js) without being translated one by one.
 *
 * English labels are built by composing field names along the key path:
 *   body,actions,a,after_value,b,name -> "Name of After Value #{b} of Actions #{a}"
 * This script does the same with translated field names and the locale's
 * composition rules, both read from src/locales/<lang>/_api-field-names.json:
 *   { "format": { ... }, "names": { "<field_name>": "<label>" } }
 *
 * "format" keys:
 *   of / ofElided / elideBefore  connector between labels ("de" / "d'" before
 *                                 the listed initial letters); or
 *   joiner                       literal text between labels, used instead of
 *                                 " <of> " when set (e.g. "の" for Japanese)
 *   reverseOrder                 put the containing field first, for languages
 *                                 that say "Actions' Name" rather than "Name of
 *                                 Actions" (Japanese: アクションの名前)
 *   lowercaseFollowing           lowercase the first letter of later labels
 *   index / indexSeparator       how an array position is shown ("n°{i}",
 *                                 "#{i}") and what precedes it (default " ")
 *   parameter / locations        label of query/path parameters
 *
 *   node scripts/translateApiFields.mjs fr
 *
 * Keys using a field name missing from "names" are left out (they fall back
 * to English at runtime) and the missing names are listed. api.errors is kept
 * as is: those messages are translated by hand.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const LOCALES = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  '..',
  'src',
  'locales'
)
const locale = process.argv[2]
if (!locale || locale === 'en') {
  console.error(
    'Usage: node scripts/translateApiFields.mjs <locale other than en>'
  )
  process.exit(1)
}

const readJson = (file) => JSON.parse(fs.readFileSync(file, 'utf8'))
const enFields = readJson(path.join(LOCALES, 'en', 'api.json')).api.fields
const { format, names } = readJson(
  path.join(LOCALES, locale, '_api-field-names.json')
)
const targetFile = path.join(LOCALES, locale, 'api.json')
const target = fs.existsSync(targetFile) ? readJson(targetFile) : {}

const isIndex = (part) => /^[a-z]$/.test(part)
const startsWithAcronym = (label) => /^[A-Z0-9]{2}/.test(label)
const elides = (label) =>
  format.elideBefore && format.elideBefore.includes(label[0].toLowerCase())

const missing = new Set()

// Mirrors buildLabel() in updateApiFields.js, with translated names
function buildLabel(parts) {
  const reversed = [...parts].reverse()
  const pieces = []
  for (let i = 0; i < reversed.length; i++) {
    const part = reversed[i]
    if (isIndex(part)) continue
    let label = names[part]
    if (label === undefined) {
      missing.add(part)
      return null
    }
    if (
      pieces.length &&
      format.lowercaseFollowing &&
      !startsWithAcronym(label)
    ) {
      label = label[0].toLowerCase() + label.slice(1)
    }
    if (i > 0 && isIndex(reversed[i - 1])) {
      label +=
        (format.indexSeparator ?? ' ') +
        format.index.replace('{i}', `{${reversed[i - 1]}}`)
    }
    pieces.push(label)
  }
  if (format.reverseOrder) pieces.reverse()
  return pieces.reduce((acc, label) => {
    if (format.joiner !== undefined) return `${acc}${format.joiner}${label}`
    return elides(label) && format.ofElided
      ? `${acc} ${format.ofElided}${label}`
      : `${acc} ${format.of} ${label}`
  })
}

const fields = {}
for (const key of Object.keys(enFields)) {
  const parts = key.split(',')
  let label
  if (parts[0] === 'body') {
    label = buildLabel(parts.slice(1))
  } else {
    // "<location>,<name>,a": parameter names are shown raw, as in English
    const location = format.locations[parts[0]]
    label = location
      ? format.parameter
          .replace('{name}', parts[1])
          .replace('{i}', `{${parts[2]}}`)
          .replace('{location}', location)
      : null
  }
  if (label) fields[key] = label
}

const output = { api: { ...target.api, fields } }
fs.writeFileSync(targetFile, JSON.stringify(output, null, 4) + '\n', 'utf8')

const total = Object.keys(enFields).length
console.log(
  `${locale}: ${Object.keys(fields).length}/${total} API field labels written to ${path.relative(process.cwd(), targetFile)}`
)
if (missing.size) {
  console.log(
    `${missing.size} field name(s) missing from _api-field-names.json:`
  )
  for (const name of [...missing].sort()) console.log(`  ${name}`)
}
