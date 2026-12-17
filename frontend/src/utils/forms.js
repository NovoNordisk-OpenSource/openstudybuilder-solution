import _isEqual from 'lodash/isEqual'

/*
 ** Compute differences between 2 forms, first form being considered as
 ** the reference one. If any difference is found in form2, it will be returned in a new Object.
 */
function getDifferences(form1, form2) {
  const keys1 = Object.keys(form1).sort()
  const keys2 = Object.keys(form2).sort()
  const result = {}

  for (const key of keys1) {
    if (!_isEqual(form1[key], form2[key])) {
      result[key] = form2[key]
    }
  }
  for (const key of keys2) {
    if (!keys1.includes(key)) {
      result[key] = form2[key]
    }
  }
  return result
}

/*
 ** Convert a number field's value for a request body. A v-text-field with
 ** type="number" emits its text as a string, while the API declares a number,
 ** so the value is converted when the payload is built. A blank field
 ** (null, undefined or '') becomes null.
 */
function toNumberOrNull(value) {
  return value === null || value === undefined || value === ''
    ? null
    : Number(value)
}

export default {
  getDifferences,
  toNumberOrNull,
}
