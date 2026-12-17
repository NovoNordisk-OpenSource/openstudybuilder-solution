import { createI18n } from 'vue-i18n'

// Every folder under src/locales/<code>/ (and src/extensions/*/locales/<code>/)
// is a language. Adding one is just adding a folder with an index.js.
const coreLocales = import.meta.glob('@/locales/*/index.js', {
  eager: true,
  import: 'default',
})
const extensionLocales = import.meta.glob('@/extensions/*/locales/*/index.js', {
  eager: true,
  import: 'default',
})

const localeCode = (path) => path.match(/\/locales\/([^/]+)\/index\.js$/)[1]

const messages = {}
for (const [path, translations] of Object.entries(coreLocales)) {
  messages[localeCode(path)] = { ...translations }
}
// Merge extension translations over core translations
for (const [path, translations] of Object.entries(extensionLocales)) {
  const code = localeCode(path)
  messages[code] = Object.assign(messages[code] || {}, translations)
}

export const AVAILABLE_LANGUAGES = Object.keys(messages)

const FALLBACK_LANGUAGE = import.meta.env.VUE_APP_I18N_FALLBACK_LOCALE || 'en'
const LANGUAGE_STORAGE_KEY = 'language'

function readStoredLanguage() {
  try {
    return localStorage.getItem(LANGUAGE_STORAGE_KEY)
  } catch {
    return null
  }
}

// The language is fixed for the lifetime of the page: stores and components
// resolve many labels once, at creation. It is read from localStorage (the
// last applied user preference) so it is known before anything renders.
const storedLanguage = readStoredLanguage()
export const INITIAL_LANGUAGE = AVAILABLE_LANGUAGES.includes(storedLanguage)
  ? storedLanguage
  : import.meta.env.VUE_APP_I18N_LOCALE || 'en'

const RTL_LANGUAGES = ['ar', 'dv', 'fa', 'he', 'ps', 'sd', 'ug', 'ur', 'yi']

function textDirection(language) {
  try {
    const locale = new Intl.Locale(language)
    const info = locale.getTextInfo?.() ?? locale.textInfo
    if (info?.direction) return info.direction
  } catch {
    // Unknown language tag: fall through to the static list
  }
  return RTL_LANGUAGES.includes(language.split('-')[0]) ? 'rtl' : 'ltr'
}

document.documentElement.lang = INITIAL_LANGUAGE
// Vuetify mirrors its own components; this covers native elements and app CSS
document.documentElement.dir = textDirection(INITIAL_LANGUAGE)

// vue-i18n's default plural rule only knows "one | other" and
// "zero | one | other". Languages with more CLDR categories (Arabic: 6, Russian
// and Polish: 4) write one form per category, in CLDR order
// (zero | one | two | few | many | other), and are resolved with Intl.
const CLDR_ORDER = ['zero', 'one', 'two', 'few', 'many', 'other']

function cldrPluralRule(language) {
  const rules = new Intl.PluralRules(language)
  const categories = rules
    .resolvedOptions()
    .pluralCategories.sort(
      (a, b) => CLDR_ORDER.indexOf(a) - CLDR_ORDER.indexOf(b)
    )
  if (categories.length <= 3) return null
  return (choice, choicesLength, defaultRule) =>
    choicesLength === categories.length
      ? categories.indexOf(rules.select(choice))
      : defaultRule(choice, choicesLength)
}

const pluralRules = Object.fromEntries(
  AVAILABLE_LANGUAGES.map((language) => [
    language,
    cldrPluralRule(language),
  ]).filter(([, rule]) => rule)
)

const instance = createI18n({
  legacy: false,
  locale: INITIAL_LANGUAGE,
  fallbackLocale: FALLBACK_LANGUAGE,
  warnHtmlMessage: false,
  pluralRules,
  messages,
})

/*
 * Persist the language preference and reload the page when it differs from
 * the one in use, so that every label is resolved again in the new language.
 * Unknown languages (no locale folder in this build) are ignored.
 */
export function applyLanguagePreference(language) {
  if (!AVAILABLE_LANGUAGES.includes(language)) {
    return false
  }
  try {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, language)
  } catch {
    // A reload cannot apply a preference that was not persisted.
    return false
  }
  if (language === instance.global.locale.value) {
    return false
  }
  window.location.reload()
  return true
}

export default instance
export const i18n = instance.global
