/*
 ** Helpers for the CT term mappings of an activity item.
 **
 ** An activity item can map to several CT terms, one per SDTMIG version range
 ** (e.g. domain LB until 3.4, then LBX from 3.4). API responses carry
 ** `from_sdtmig_version` / `to_sdtmig_version` on each term; POST/PATCH bodies
 ** accept only `from_sdtmig_version` (the API derives `to_sdtmig_version`).
 ** PATCH replaces the whole list, so every versioned mapping must be sent back
 ** with its `from_sdtmig_version` or the version information is lost.
 **
 ** The API sorts mappings by `from_sdtmig_version` (unversioned first), so the
 ** first entry is the one the single-term selectors of the forms edit.
 */

export function getCtTermUid(term) {
  return term?.term_uid || term?.uid || null
}

/*
 ** Display label of a mapping's SDTMIG version range: "From x" when it has a
 ** from_sdtmig_version, "Until x" when it only has a to_sdtmig_version, null
 ** when it has neither. `t` is vue-i18n's translate function.
 */
export function getSdtmigVersionLabel(term, t) {
  if (term?.from_sdtmig_version) {
    return t('SdtmigVersionChip.from', { version: term.from_sdtmig_version })
  }
  if (term?.to_sdtmig_version) {
    return t('SdtmigVersionChip.until', { version: term.to_sdtmig_version })
  }
  return null
}

/*
 ** Convert a CT term (API response shape or form shape) into the shape
 ** expected by the API in activity item POST/PATCH bodies.
 ** `from_sdtmig_version` is only sent when set.
 */
export function toCtTermInput(term) {
  const result = {
    term_uid: getCtTermUid(term),
    codelist_uid: term.codelist_uid,
  }
  if (term.from_sdtmig_version) {
    result.from_sdtmig_version = term.from_sdtmig_version
  }
  return result
}

/*
 ** Used when a single-term selector replaces the first (primary) mapping of
 ** an item: the new term keeps the primary mapping's `from_sdtmig_version` only
 ** if it is the same term (no version is invented for a new term), and every
 ** other versioned mapping is kept untouched.
 */
export function replacePrimaryCtTerm(newTerm, previousTerms) {
  const previous = previousTerms || []
  const primary = previous[0]
  const term = { ...newTerm }
  if (
    primary?.from_sdtmig_version &&
    getCtTermUid(primary) === getCtTermUid(newTerm)
  ) {
    term.from_sdtmig_version = primary.from_sdtmig_version
  }
  const otherVersionedMappings = previous
    .slice(1)
    .filter((item) => item.from_sdtmig_version)
    .map(toCtTermInput)
  return [term, ...otherVersionedMappings]
}

/*
 ** Used by multiple-term selectors: builds the term list for the selected
 ** term uids, re-creating every previous mapping of a still-selected term with
 ** its `from_sdtmig_version`. Newly selected terms get no version; mappings of
 ** deselected terms are dropped.
 */
export function selectCtTermsPreservingVersions(
  termUids,
  codelistUid,
  previousTerms
) {
  const previous = previousTerms || []
  const result = []
  for (const termUid of new Set(termUids)) {
    const mappings = previous.filter((item) => getCtTermUid(item) === termUid)
    if (!mappings.length) {
      result.push({ term_uid: termUid, codelist_uid: codelistUid })
      continue
    }
    for (const mapping of mappings) {
      const term = { term_uid: termUid, codelist_uid: codelistUid }
      if (mapping.from_sdtmig_version) {
        term.from_sdtmig_version = mapping.from_sdtmig_version
      }
      result.push(term)
    }
  }
  return result
}
