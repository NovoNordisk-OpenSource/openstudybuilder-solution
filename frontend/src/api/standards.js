import repository from './repository'

const resource = 'standards'

function buildSponsorModelImportForm({
  modelInfo,
  datasetsFile,
  variablesFile,
  newFields,
  analysisFingerprint,
}) {
  const data = new FormData()
  data.append('model_info', JSON.stringify(modelInfo))
  data.append('datasets_file', datasetsFile)
  data.append('variables_file', variablesFile)
  if (newFields && newFields.length) {
    data.append('new_fields', JSON.stringify(newFields))
  }
  if (analysisFingerprint) {
    data.append('analysis_fingerprint', analysisFingerprint)
  }
  return data
}

export default {
  getAllModels(params) {
    return repository.get(`${resource}/data-models`, { params })
  },
  getModelByUid(uid) {
    return repository.get(`${resource}/data-models/${uid}`)
  },
  getDatasetClasses(params) {
    return repository.get(`${resource}/dataset-classes`, { params })
  },
  getClassVariables(params) {
    return repository.get(`${resource}/class-variables`, { params })
  },
  getAllGuides(params) {
    return repository.get(`${resource}/data-model-igs`, { params })
  },
  getDatasets(params) {
    return repository.get(`${resource}/datasets`, { params })
  },
  getDatasetVariables(params) {
    return repository.get(`${resource}/dataset-variables`, { params })
  },
  getSponsorModels(params) {
    return repository.get(`${resource}/sponsor-models/models`, { params })
  },
  getSponsorModelDatasets(params) {
    return repository.get(`${resource}/sponsor-models/datasets`, { params })
  },
  getSponsorModelDatasetVariables(params) {
    return repository.get(`${resource}/sponsor-models/dataset-variables`, {
      params,
    })
  },
  getSponsorModelSchema(schemaVersion, libraryName = undefined) {
    const params = libraryName ? { library_name: libraryName } : undefined
    return repository.get(
      `${resource}/sponsor-models/schema/${schemaVersion}`,
      {
        params,
      }
    )
  },
  getSponsorModelSchemas(params) {
    return repository.get(`${resource}/sponsor-models/schema`, { params })
  },
  // Reads the two CSV files and reports what importing them would do; nothing is
  // stored. `modelInfo` and `newFields` travel as JSON strings inside the multipart
  // form. No Content-Type is set: the browser adds the multipart boundary.
  analyzeSponsorModelImport(payload) {
    return repository.post(
      `${resource}/sponsor-models/imports/analysis`,
      buildSponsorModelImportForm(payload)
    )
  },
  // Starts the import job (202, a JobResponse). `payload.analysisFingerprint` is the
  // value of the analysis the user approved; the API answers 409 when it is stale.
  importSponsorModel(payload) {
    return repository.post(
      `${resource}/sponsor-models/imports`,
      buildSponsorModelImportForm(payload)
    )
  },
  // The stored YAML text of a schema version, as a Blob (a plain GET would not
  // send the auth header from a link).
  downloadSponsorModelSchemaYaml(schemaVersion, libraryName = undefined) {
    return repository.get(
      `${resource}/sponsor-models/schema/${schemaVersion}/yaml`,
      {
        params: libraryName ? { library_name: libraryName } : undefined,
        responseType: 'blob',
      }
    )
  },
}
