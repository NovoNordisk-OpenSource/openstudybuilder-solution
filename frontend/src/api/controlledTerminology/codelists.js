import repository from '../repository'

const resource = 'ct/codelists'

export default {
  getAll(params) {
    return repository.get(`${resource}`, { params })
  },
  getAttributes(params) {
    return repository.get(`${resource}/attributes`, { params })
  },
  getTerms(params) {
    return repository.get(`${resource}/terms`, { params })
  },
  getTermsTableSchema() {
    return repository.get(`${resource}/terms/table-schema`)
  },
  getCodelistTerms(codelistUid, params) {
    return repository.get(`${resource}/${codelistUid}/terms`, { params })
  },
}
