import repository from '../repositoryStandardsImport'

const resource = 'effective-dates'

export default {
  getDashboard(effectiveDate) {
    return repository.get(`${resource}/${effectiveDate}/dashboard`)
  },
  // `indexes: null` sends a list (`review_status`) as a repeated parameter, the way
  // FastAPI reads it.
  getCodelists(effectiveDate, params) {
    return repository.get(`${resource}/${effectiveDate}/codelists`, {
      params,
      paramsSerializer: { indexes: null },
    })
  },
  getCodelist(effectiveDate, codelistId, params) {
    return repository.get(
      `${resource}/${effectiveDate}/codelists/${codelistId}`,
      { params }
    )
  },
  markReviewed(effectiveDate, codelistId) {
    return repository.post(
      `${resource}/${effectiveDate}/codelists/${codelistId}/review`
    )
  },
  getTerms(effectiveDate, params) {
    return repository.get(`${resource}/${effectiveDate}/terms`, {
      params,
      paramsSerializer: { indexes: null },
    })
  },
  getTerm(effectiveDate, conceptId) {
    return repository.get(`${resource}/${effectiveDate}/terms/${conceptId}`)
  },
}
