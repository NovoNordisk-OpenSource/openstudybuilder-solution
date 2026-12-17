import repository from '../repositoryStandardsImport'

const resource = 'resolution-rules'

export default {
  getOverview(params) {
    return repository.get(`${resource}/overview`, { params })
  },
  update(uid, data) {
    return repository.patch(`${resource}/${encodeURIComponent(uid)}`, data)
  },
  delete(uid) {
    return repository.delete(`${resource}/${encodeURIComponent(uid)}`)
  },
}
