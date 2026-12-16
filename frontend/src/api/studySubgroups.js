import repository from './repository'

const resource = 'studies'

export default {
  // Subgroup factors
  getFactors(studyUid, params) {
    return repository.get(`${resource}/${studyUid}/study-subgroup-factors`, {
      params,
    })
  },
  getFactor(studyUid, factorUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}`
    )
  },
  createFactor(studyUid, data) {
    return repository.post(
      `${resource}/${studyUid}/study-subgroup-factors`,
      data
    )
  },
  editFactor(studyUid, factorUid, data, clearDataResponseValues = false) {
    return repository.patch(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}`,
      data,
      { params: { clear_data_response_values: clearDataResponseValues } }
    )
  },
  // Levels that would lose their data response value with the given instance
  getFactorDataResponseValueConflicts(
    studyUid,
    factorUid,
    activityInstanceUid
  ) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}/data-response-value-conflicts`,
      { params: { activity_instance_uid: activityInstanceUid } }
    )
  },
  deleteFactor(studyUid, factorUid) {
    return repository.delete(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}`
    )
  },
  updateFactorOrder(studyUid, factorUid, newOrder) {
    return repository.patch(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}/order`,
      { new_order: newOrder }
    )
  },
  getFactorVersions(studyUid, factorUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}/audit-trail`
    )
  },
  getFactorsVersions(studyUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-factors/audit-trail`
    )
  },
  // Terms a level of the factor may use as data response value.
  // NOTE: requires a backend endpoint that is not part of study_subgroups.py yet.
  getFactorDataResponseValues(studyUid, factorUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-factors/${factorUid}/data-response-values`,
      { ignoreErrors: true }
    )
  },

  // Subgroup levels
  getLevels(studyUid, params) {
    return repository.get(`${resource}/${studyUid}/study-subgroup-levels`, {
      params,
    })
  },
  getLevel(studyUid, levelUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-levels/${levelUid}`
    )
  },
  createLevel(studyUid, data) {
    return repository.post(
      `${resource}/${studyUid}/study-subgroup-levels`,
      data
    )
  },
  editLevel(studyUid, levelUid, data) {
    return repository.patch(
      `${resource}/${studyUid}/study-subgroup-levels/${levelUid}`,
      data
    )
  },
  deleteLevel(studyUid, levelUid) {
    return repository.delete(
      `${resource}/${studyUid}/study-subgroup-levels/${levelUid}`
    )
  },
  updateLevelOrder(studyUid, levelUid, newOrder) {
    return repository.patch(
      `${resource}/${studyUid}/study-subgroup-levels/${levelUid}/order`,
      { new_order: newOrder }
    )
  },
  getLevelVersions(studyUid, levelUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-levels/${levelUid}/audit-trail`
    )
  },
  getLevelsVersions(studyUid) {
    return repository.get(
      `${resource}/${studyUid}/study-subgroup-levels/audit-trail`
    )
  },
}
