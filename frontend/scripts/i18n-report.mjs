#!/usr/bin/env node
/**
 * Report translation coverage of every locale against English.
 *
 * Compares each src/locales/<code>/*.json (and src/extensions/<name>/locales/<code>/*.json)
 * with its English counterpart, key by key.
 *
 *   node scripts/i18n-report.mjs                 # summary for every locale
 *   node scripts/i18n-report.mjs --locale fr     # one locale only
 *   node scripts/i18n-report.mjs --list          # also print the missing / obsolete keys
 *   node scripts/i18n-report.mjs --check         # exit 1 when any key is missing
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')
const REFERENCE = 'en'

const args = process.argv.slice(2)
const list = args.includes('--list')
const check = args.includes('--check')
const localeArg = args.includes('--locale')
  ? args[args.indexOf('--locale') + 1]
  : null

function flatten(object, prefix = '', out = new Map()) {
  for (const [key, value] of Object.entries(object)) {
    const fullKey = prefix ? `${prefix}.${key}` : key
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      flatten(value, fullKey, out)
    } else {
      out.set(fullKey, value)
    }
  }
  return out
}

// Locale roots: the core one, then one per extension that ships translations
const roots = [{ name: 'core', dir: path.join(SRC, 'locales') }]
const extensionsDir = path.join(SRC, 'extensions')
for (const extension of fs.readdirSync(extensionsDir)) {
  const dir = path.join(extensionsDir, extension, 'locales')
  if (fs.existsSync(dir)) roots.push({ name: `extension ${extension}`, dir })
}

const subdirs = (dir) =>
  fs
    .readdirSync(dir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)

const jsonFiles = (dir) =>
  fs.existsSync(dir)
    ? fs.readdirSync(dir).filter((f) => f.endsWith('.json'))
    : []

const readKeys = (file) =>
  fs.existsSync(file)
    ? flatten(JSON.parse(fs.readFileSync(file, 'utf8')))
    : new Map()

const locales = new Set(roots.flatMap((root) => subdirs(root.dir)))
locales.delete(REFERENCE)
const targets = localeArg ? [localeArg] : [...locales].sort()

if (!targets.length) {
  console.log(`No locale besides '${REFERENCE}' found.`)
  process.exit(0)
}

let anyMissing = false
for (const locale of targets) {
  let total = 0
  let translated = 0
  const missing = []
  const obsolete = []
  let sameAsReference = 0

  for (const root of roots) {
    const referenceDir = path.join(root.dir, REFERENCE)
    const localeDir = path.join(root.dir, locale)
    for (const file of jsonFiles(referenceDir)) {
      const reference = readKeys(path.join(referenceDir, file))
      const translation = readKeys(path.join(localeDir, file))
      const where = `${root.name}: ${file}`
      for (const [key, value] of reference) {
        total++
        if (translation.has(key)) {
          translated++
          if (translation.get(key) === value && typeof value === 'string')
            sameAsReference++
        } else {
          missing.push(`${where}  ${key}`)
        }
      }
      for (const key of translation.keys()) {
        if (!reference.has(key)) obsolete.push(`${where}  ${key}`)
      }
    }
  }

  const percent = total ? ((100 * translated) / total).toFixed(1) : '100.0'
  console.log(
    `${locale}: ${translated}/${total} keys translated (${percent}%), ` +
      `${missing.length} missing, ${obsolete.length} obsolete, ` +
      `${sameAsReference} identical to '${REFERENCE}'`
  )
  if (list) {
    for (const key of missing) console.log(`  missing   ${key}`)
    for (const key of obsolete) console.log(`  obsolete  ${key}`)
  }
  if (missing.length) anyMissing = true
}

if (check && anyMissing) process.exit(1)
