/**
 * Hand-tuned demo fixtures for the library slice.
 *
 * Add entries here when the schema-walked placeholders break a view — e.g. when
 * the UI expects a coherent enumeration of real-world values rather than
 * synthetic "X A / X B / X C" labels.
 *
 * Same handler shape as studies.js: { method, regex, respond(ctx) }.
 */

// Mutable demo state: enabled is independent of status (Final/Retired).
const DEMO_FEATURE_FLAGS = [
  'activity_instance_wizard_stepper_interventions',
  'new_activity_instance_wizard_stepper',
  'complexity_score_calculation',
  'complexity_score_details',
  'compounds_library',
  'compounds_studies',
  'loinc_dictionary',
  'meddra_dictionary',
  'soa_protocol_lab_table',
  'streamline_placeholder_activities',
  'studies_view_listings_analysis_study_metadata_new',
  'study_data_suppliers',
  'nsvs_library',
  'study_epoch_lag_time',
  'study_epoch_ae_lag_time',
  'study_auxiliary_devices',
  'study_migration_details',
].map((name, idx) => ({
  uid: `FeatureFlag_${String(idx + 1).padStart(6, '0')}`,
  section: name.endsWith('_library') ? 'library' : 'studies',
  feature: name,
  name,
  enabled: true,
  status: 'Final',
  // Every third flag was switched on after being created switched off.
  version: idx % 3 === 0 ? '1.1' : '1.0',
}))

function findDemoFeatureFlag(uid) {
  return DEMO_FEATURE_FLAGS.find((flag) => flag.uid === uid)
}

// Version history per flag uid, newest first. PATCH appends here; the
// activate/inactivate endpoints leave the version untouched, as in the API.
const DEMO_FEATURE_FLAG_HISTORY = new Map()

// Lifecycle changes do not create versions, so only the open version follows
// the flag's current status.
function getDemoFeatureFlagVersions(flag) {
  return (DEMO_FEATURE_FLAG_HISTORY.get(flag.uid) ?? []).map(
    (version, index) => ({
      ...version,
      status: index === 0 ? flag.status : 'Final',
    })
  )
}

function snapshotDemoFeatureFlag(flag, fields) {
  return {
    uid: flag.uid,
    section: flag.section,
    feature: flag.feature,
    name: flag.name,
    enabled: flag.enabled,
    description: flag.description ?? null,
    version: flag.version,
    end_date: null,
    author_username: 'demo-user',
    changes: [],
    ...fields,
  }
}

function recordDemoFeatureFlagVersion(flag, fields) {
  const history = DEMO_FEATURE_FLAG_HISTORY.get(flag.uid) ?? []
  const startDate = fields.start_date ?? new Date().toISOString()
  if (history.length > 0) {
    history[0].end_date = startDate
  }
  history.unshift(
    snapshotDemoFeatureFlag(flag, { ...fields, start_date: startDate })
  )
  DEMO_FEATURE_FLAG_HISTORY.set(flag.uid, history)
}

DEMO_FEATURE_FLAGS.forEach((flag, idx) => {
  const createdAt = Date.UTC(2025, 0, 15, 9, idx)
  const createdVersion = flag.version
  if (createdVersion === '1.1') {
    flag.version = '1.0'
    flag.enabled = false
    recordDemoFeatureFlagVersion(flag, {
      start_date: new Date(createdAt).toISOString(),
      change_description: 'Initial version',
    })
    flag.version = createdVersion
    flag.enabled = true
    recordDemoFeatureFlagVersion(flag, {
      start_date: new Date(createdAt + 86_400_000).toISOString(),
      change_description: 'Enabled feature flag',
      changes: ['enabled'],
    })
  } else {
    recordDemoFeatureFlagVersion(flag, {
      start_date: new Date(createdAt).toISOString(),
      change_description: 'Initial version',
    })
  }
})

function bumpMinorVersion(version) {
  const [majorRaw, minorRaw] = String(version || '1.0').split('.')
  const major = Number.parseInt(majorRaw, 10)
  const minor = Number.parseInt(minorRaw, 10)
  const nextMajor = Number.isNaN(major) ? 1 : major
  const nextMinor = Number.isNaN(minor) ? 1 : minor + 1
  return `${nextMajor}.${nextMinor}`
}

const CT_CATALOGUES = [
  { name: 'SDTM CT', library_name: 'CDISC' },
  { name: 'SEND CT', library_name: 'CDISC' },
  { name: 'ADAM CT', library_name: 'CDISC' },
  { name: 'CDASH CT', library_name: 'CDISC' },
  { name: 'COA CT', library_name: 'CDISC' },
  { name: 'Protocol CT', library_name: 'CDISC' },
  { name: 'QRS CT', library_name: 'CDISC' },
  { name: 'QS CT', library_name: 'CDISC' },
]

// Minimal Activity object — schema walker leaves `used_by_studies` null on
// some cycles, but BaseActivityOverview unconditionally reads
// `item.used_by_studies` and `item.possible_actions`.
function buildActivity(uid) {
  return {
    uid,
    name: 'Demo Activity',
    name_sentence_case: 'Demo activity',
    definition: 'Synthetic demo activity for offline mode.',
    abbreviation: null,
    library_name: 'Sponsor',
    nci_concept_id: null,
    nci_concept_name: null,
    synonyms: [],
    activity_groupings: [],
    request_rationale: null,
    is_request_final: false,
    is_request_rejected: false,
    contact_person: null,
    reason_for_rejecting: null,
    requester_study_id: null,
    replaced_by_activity: null,
    is_data_collected: true,
    is_multiple_selection_allowed: true,
    is_finalized: false,
    is_used_by_legacy_instances: false,
    status: 'Draft',
    version: '0.1',
    change_description: 'Initial draft',
    author_username: 'demo-user',
    start_date: '2026-01-15T10:00:00Z',
    end_date: null,
    possible_actions: ['edit', 'approve', 'delete'],
    used_by_studies: [],
  }
}

function buildActivityOverview(uid) {
  return {
    activity: buildActivity(uid),
    activity_groupings: [],
    activity_instances: [],
    all_versions: ['0.1'],
  }
}

function buildActivityItemClassOverview(uid) {
  return {
    activity_item_class: {
      uid,
      name: 'Demo Activity Item Class',
      definition: 'Synthetic demo item class for offline mode.',
      nci_code: null,
      order: 1,
      mandatory: false,
      data_type: { uid: 'CT_DATA_TYPE_TEXT', name: 'Text' },
      role: { uid: 'CT_ROLE_TOPIC', name: 'Topic' },
      library_name: 'Sponsor',
      status: 'Draft',
      version: '0.1',
      start_date: '2026-01-15T10:00:00Z',
      end_date: null,
      author_username: 'demo-user',
      modified_date: '2026-01-15T10:00:00Z',
      possible_actions: ['edit', 'approve', 'delete'],
    },
    activity_instance_classes: [],
    all_versions: ['0.1'],
  }
}

function buildGroup(uid) {
  return {
    uid,
    name: 'Demo Activity Group',
    name_sentence_case: 'Demo activity group',
    definition: 'Synthetic demo group for offline mode.',
    abbreviation: null,
    library_name: 'Sponsor',
    status: 'Draft',
    version: '0.1',
    start_date: '2026-01-15T10:00:00Z',
    end_date: null,
    author_username: 'demo-user',
    change_description: 'Initial draft',
    possible_actions: ['edit', 'approve', 'delete'],
  }
}

function buildGroupOverview(uid) {
  // The view sets `subgroups: null` on the happy path which trips a
  // temporal-dead-zone bug in GroupOverview.vue's immediate-watcher. Routing
  // through the fallback (`/overview`) lets us provide a non-null
  // `subgroups` array so the watcher avoids the broken branch.
  return {
    group: buildGroup(uid),
    subgroups: [],
    all_versions: ['0.1'],
  }
}

// ActivityInstanceForm fetches this list filtered by `name` to build the
// step-2 "activity instance class" dropdown. The generic schema walker
// ignores query filters and fabricates unrelated placeholder names, so the
// wizard would never offer "Interventions" — hand-mock the small set of
// real class names the form actually looks for.
const ACTIVITY_INSTANCE_CLASSES = [
  {
    uid: 'ActivityInstanceClass_000000',
    name: 'ActivityInstanceClass',
    order: 0,
    level: 0,
    is_domain_specific: false,
    parent_class: null,
    definition: 'Synthetic demo root activity instance class for offline mode.',
    library_name: 'Sponsor',
    status: 'Final',
    version: '1.0',
    change_description: 'Approved',
    author_username: 'demo-user',
    start_date: '2026-01-15T10:00:00Z',
    end_date: null,
    possible_actions: ['new_version'],
  },
  {
    uid: 'ActivityInstanceClass_000001',
    name: 'NumericFindings',
    order: 1,
    level: 3,
    is_domain_specific: true,
    parent_class: null,
    definition: 'Synthetic demo activity instance class for offline mode.',
    library_name: 'Sponsor',
    status: 'Final',
    version: '1.0',
    change_description: 'Approved',
    author_username: 'demo-user',
    start_date: '2026-01-15T10:00:00Z',
    end_date: null,
    possible_actions: ['new_version'],
  },
  {
    uid: 'ActivityInstanceClass_000002',
    name: 'Interventions',
    order: 2,
    level: 3,
    is_domain_specific: true,
    parent_class: null,
    definition: 'Synthetic demo activity instance class for offline mode.',
    library_name: 'Sponsor',
    status: 'Final',
    version: '1.0',
    change_description: 'Approved',
    author_username: 'demo-user',
    start_date: '2026-01-15T10:00:00Z',
    end_date: null,
    possible_actions: ['new_version'],
  },
]

function parseFilters(params) {
  if (!params?.filters) {
    return {}
  }
  try {
    return JSON.parse(params.filters)
  } catch {
    return {}
  }
}

// Mirrors the table schema of the codelists listing declared by the API models.
const field = (key, type, options = {}) => ({
  key,
  type,
  search: 'none',
  filter: 'none',
  fulltext: false,
  semantic: false,
  ...options,
})
const SEARCHABLE_FIELDS = [
  'codelist_uid',
  'name.name',
  'attributes.name',
  'attributes.submission_value',
  'attributes.nci_preferred_name',
  'attributes.definition',
]
const CODELISTS_TABLE_SCHEMA = {
  fields: [
    field('catalogue_names', 'list'),
    field('codelist_uid', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('name.name', 'string', {
      search: 'default',
      fulltext: true,
      semantic: true,
    }),
    field('name.template_parameter', 'boolean', { filter: 'facet' }),
    field('name.is_ordinal', 'boolean', { filter: 'facet' }),
    field('name.codelist_type', 'string', { filter: 'facet' }),
    field('name.status', 'string', { filter: 'facet' }),
    field('name.start_date', 'datetime', { filter: 'range' }),
    field('attributes.name', 'string', { search: 'opt_in' }),
    field('attributes.submission_value', 'string', {
      search: 'opt_in',
      fulltext: true,
    }),
    field('attributes.nci_preferred_name', 'string', { search: 'default' }),
    field('attributes.definition', 'string', { search: 'opt_in' }),
    field('attributes.extensible', 'boolean', { filter: 'facet' }),
    field('attributes.status', 'string', { filter: 'facet' }),
    field('attributes.start_date', 'datetime', { filter: 'range' }),
    field('paired_codelist.name', 'string', { filter: 'facet' }),
    field('score', 'number'),
  ],
  search: {
    default_fields: ['name.name', 'attributes.nci_preferred_name'],
    opt_in_fields: [
      'codelist_uid',
      'attributes.name',
      'attributes.submission_value',
      'attributes.definition',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: SEARCHABLE_FIELDS,
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: SEARCHABLE_FIELDS,
      },
      {
        mode: 'fulltext',
        enabled: true,
        ranked: true,
        fields: ['name.name', 'attributes.submission_value'],
      },
      {
        mode: 'semantic',
        enabled: true,
        ranked: true,
        fields: ['name.name'],
      },
    ],
    score_field: 'score',
  },
}

// Only the fields the API flags: the others are not searchable and keep the filters of their table.
const TERMS_TABLE_SCHEMA = {
  fields: [
    field('library_name', 'string', { filter: 'facet' }),
    field('name.sponsor_preferred_name', 'string', {
      search: 'default',
      fulltext: true,
      semantic: true,
    }),
    field('name.start_date', 'datetime', { filter: 'range' }),
    field('name.status', 'string', { filter: 'facet' }),
    field('attributes.concept_id', 'string', {
      search: 'opt_in',
      fulltext: true,
    }),
    field('attributes.nci_preferred_name', 'string', {
      search: 'default',
      fulltext: true,
    }),
    field('attributes.synonyms', 'list', {
      search: 'default',
      fulltext: true,
    }),
    field('attributes.definition', 'string', {
      search: 'opt_in',
      fulltext: true,
    }),
    field('attributes.start_date', 'datetime', { filter: 'range' }),
    field('attributes.status', 'string', { filter: 'facet' }),
    field('score', 'number'),
  ],
  search: {
    default_fields: [
      'name.sponsor_preferred_name',
      'attributes.nci_preferred_name',
      'attributes.synonyms',
    ],
    opt_in_fields: ['attributes.concept_id', 'attributes.definition'],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name.sponsor_preferred_name',
          'attributes.concept_id',
          'attributes.nci_preferred_name',
          'attributes.synonyms',
          'attributes.definition',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name.sponsor_preferred_name',
          'attributes.concept_id',
          'attributes.nci_preferred_name',
          'attributes.synonyms',
          'attributes.definition',
        ],
      },
      {
        mode: 'fulltext',
        enabled: true,
        ranked: true,
        fields: [
          'name.sponsor_preferred_name',
          'attributes.concept_id',
          'attributes.nci_preferred_name',
          'attributes.synonyms',
          'attributes.definition',
        ],
      },
      {
        mode: 'semantic',
        enabled: true,
        ranked: true,
        fields: ['name.sponsor_preferred_name'],
      },
    ],
    score_field: 'score',
  },
}

const CODELIST_TERMS_TABLE_SCHEMA = {
  fields: [
    field('order', 'integer', { filter: 'facet' }),
    field('ordinal', 'number', { filter: 'facet' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('sponsor_preferred_name', 'string', {
      search: 'default',
      fulltext: true,
      semantic: true,
    }),
    field('concept_id', 'string', { search: 'opt_in', fulltext: true }),
    field('nci_preferred_name', 'string', { search: 'opt_in', fulltext: true }),
    field('definition', 'string', { search: 'opt_in', fulltext: true }),
    field('name_date', 'datetime', { filter: 'range' }),
    field('name_status', 'string', { filter: 'facet' }),
    field('attributes_date', 'datetime', { filter: 'range' }),
    field('attributes_status', 'string', { filter: 'facet' }),
    field('start_date', 'datetime', { filter: 'range' }),
    field('end_date', 'datetime', { filter: 'range' }),
    field('submission_value', 'string', { search: 'opt_in', fulltext: true }),
    field('score', 'number'),
  ],
  search: {
    default_fields: ['sponsor_preferred_name'],
    opt_in_fields: [
      'concept_id',
      'nci_preferred_name',
      'definition',
      'submission_value',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'sponsor_preferred_name',
          'concept_id',
          'nci_preferred_name',
          'definition',
          'submission_value',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'sponsor_preferred_name',
          'concept_id',
          'nci_preferred_name',
          'definition',
          'submission_value',
        ],
      },
      {
        mode: 'fulltext',
        enabled: true,
        ranked: true,
        fields: [
          'sponsor_preferred_name',
          'concept_id',
          'nci_preferred_name',
          'definition',
          'submission_value',
        ],
      },
      {
        mode: 'semantic',
        enabled: true,
        ranked: true,
        fields: ['sponsor_preferred_name'],
      },
    ],
    score_field: 'score',
  },
}

// Dictionary listings: only contains and word search, no full-text or semantic.
const DICTIONARY_TERMS_TABLE_SCHEMA = {
  fields: [
    field('dictionary_id', 'string', { search: 'opt_in' }),
    field('name', 'string', { search: 'default' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: ['dictionary_id', 'abbreviation', 'definition'],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: ['dictionary_id', 'name', 'abbreviation', 'definition'],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: ['dictionary_id', 'name', 'abbreviation', 'definition'],
      },
    ],
    score_field: 'score',
  },
}

const DICTIONARY_SUBSTANCES_TABLE_SCHEMA = {
  fields: [
    field('dictionary_id', 'string', { search: 'opt_in' }),
    field('name', 'string', { search: 'default' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: ['dictionary_id', 'abbreviation', 'definition'],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: ['dictionary_id', 'name', 'abbreviation', 'definition'],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: ['dictionary_id', 'name', 'abbreviation', 'definition'],
      },
    ],
    score_field: 'score',
  },
}

// Activities library listings: contains search, and full-text on the name of activities and instances.
const ACTIVITIES_TABLE_SCHEMA = {
  fields: [
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
    field('version', 'string', { filter: 'facet' }),
    field('author_username', 'string', { filter: 'facet' }),
    field('name', 'string', { search: 'default', fulltext: true }),
    field('name_sentence_case', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('nci_concept_id', 'string', { search: 'opt_in' }),
    field('nci_concept_name', 'string', { search: 'opt_in' }),
    field('request_rationale', 'string', { search: 'opt_in' }),
    field('contact_person', 'string', { search: 'opt_in' }),
    field('reason_for_rejecting', 'string', { search: 'opt_in' }),
    field('is_data_collected', 'boolean', { filter: 'facet' }),
    field('is_used_by_legacy_instances', 'boolean', { filter: 'facet' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: [
      'name_sentence_case',
      'definition',
      'abbreviation',
      'nci_concept_id',
      'nci_concept_name',
      'request_rationale',
      'contact_person',
      'reason_for_rejecting',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
          'request_rationale',
          'contact_person',
          'reason_for_rejecting',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
          'request_rationale',
          'contact_person',
          'reason_for_rejecting',
        ],
      },
      { mode: 'fulltext', enabled: true, ranked: true, fields: ['name'] },
    ],
    score_field: 'score',
  },
}

const ACTIVITY_INSTANCES_TABLE_SCHEMA = {
  fields: [
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
    field('version', 'string', { filter: 'facet' }),
    field('author_username', 'string', { filter: 'facet' }),
    field('name', 'string', { search: 'default', fulltext: true }),
    field('name_sentence_case', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('nci_concept_id', 'string', { search: 'opt_in' }),
    field('nci_concept_name', 'string', { search: 'opt_in' }),
    field('topic_code', 'string', { search: 'opt_in' }),
    field('adam_param_code', 'string', { search: 'opt_in' }),
    field('is_research_lab', 'boolean', { filter: 'facet' }),
    field('is_required_for_activity', 'boolean', { filter: 'facet' }),
    field('is_default_selected_for_activity', 'boolean', { filter: 'facet' }),
    field('is_data_sharing', 'boolean', { filter: 'facet' }),
    field('is_legacy_usage', 'boolean', { filter: 'facet' }),
    field('legacy_description', 'string', { search: 'opt_in' }),
    field('activity_instance_class.name', 'string', { filter: 'facet' }),
    field('activity_name', 'string', { filter: 'facet' }),
    field('sdtm_domain', 'string', { filter: 'facet' }),
    field('groupings_status', 'string', { filter: 'facet' }),
    field('groupings_start_date', 'datetime', { filter: 'range' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: [
      'name_sentence_case',
      'definition',
      'abbreviation',
      'nci_concept_id',
      'nci_concept_name',
      'topic_code',
      'adam_param_code',
      'legacy_description',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
          'topic_code',
          'adam_param_code',
          'legacy_description',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
          'topic_code',
          'adam_param_code',
          'legacy_description',
        ],
      },
      { mode: 'fulltext', enabled: true, ranked: true, fields: ['name'] },
    ],
    score_field: 'score',
  },
}

const ACTIVITY_GROUPS_TABLE_SCHEMA = {
  fields: [
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
    field('version', 'string', { filter: 'facet' }),
    field('name', 'string', { search: 'default' }),
    field('name_sentence_case', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('nci_concept_id', 'string', { search: 'opt_in' }),
    field('nci_concept_name', 'string', { search: 'opt_in' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: [
      'name_sentence_case',
      'definition',
      'abbreviation',
      'nci_concept_id',
      'nci_concept_name',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
    ],
    score_field: 'score',
  },
}

const ACTIVITY_SUBGROUPS_TABLE_SCHEMA = {
  fields: [
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
    field('version', 'string', { filter: 'facet' }),
    field('name', 'string', { search: 'default' }),
    field('name_sentence_case', 'string', { search: 'opt_in' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('abbreviation', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('nci_concept_id', 'string', { search: 'opt_in' }),
    field('nci_concept_name', 'string', { search: 'opt_in' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: [
      'name_sentence_case',
      'definition',
      'abbreviation',
      'nci_concept_id',
      'nci_concept_name',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'name_sentence_case',
          'definition',
          'abbreviation',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
    ],
    score_field: 'score',
  },
}

const ACTIVITY_ITEM_CLASSES_TABLE_SCHEMA = {
  fields: [
    field('start_date', 'datetime', { filter: 'range' }),
    field('status', 'string', { filter: 'facet' }),
    field('version', 'string', { filter: 'facet' }),
    field('author_username', 'string', { filter: 'facet' }),
    field('name', 'string', { search: 'default' }),
    field('definition', 'string', { search: 'opt_in' }),
    field('label', 'string', { search: 'opt_in' }),
    field('library_name', 'string', { filter: 'facet' }),
    field('nci_concept_id', 'string', { search: 'opt_in' }),
    field('nci_concept_name', 'string', { search: 'opt_in' }),
  ],
  search: {
    default_fields: ['name'],
    opt_in_fields: [
      'definition',
      'label',
      'nci_concept_id',
      'nci_concept_name',
    ],
    modes: [
      {
        mode: 'contains',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'definition',
          'label',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
      {
        mode: 'word',
        enabled: true,
        ranked: false,
        fields: [
          'name',
          'definition',
          'label',
          'nci_concept_id',
          'nci_concept_name',
        ],
      },
    ],
    score_field: 'score',
  },
}

const DEMO_CODELIST_TERMS = {
  SEMTCDT: [
    {
      term_uid: 'CTTerm_DT_CTTERM',
      sponsor_preferred_name: 'CT Term',
      name: 'CT Term',
      submission_value: 'ctTerm',
      definition: 'Controlled terminology term',
    },
    {
      term_uid: 'CTTerm_DT_TEXT',
      sponsor_preferred_name: 'Text',
      name: 'Text',
      submission_value: 'text',
      definition: 'Free text',
    },
  ],
  // CRF item data types. The item form shows its length and significant
  // digits fields only for real ODM type names, which the schema walker does
  // not produce.
  CODMDT: [
    {
      term_uid: 'CTTerm_CODMDT_FLOAT',
      sponsor_preferred_name: 'float',
      name: 'float',
      submission_value: 'float',
      definition: 'Floating point value',
    },
    {
      term_uid: 'CTTerm_CODMDT_INTEGER',
      sponsor_preferred_name: 'integer',
      name: 'integer',
      submission_value: 'integer',
      definition: 'Integer value',
    },
    {
      term_uid: 'CTTerm_CODMDT_TEXT',
      sponsor_preferred_name: 'text',
      name: 'text',
      submission_value: 'text',
      definition: 'Free text value',
    },
  ],
  // Same terms as import_sponsor_data/datafiles/sponsor_library/age_*_rule.csv
  AGE_AT_BASELINE_RL: [
    {
      term_uid: 'CTTerm_AGE_BL_1',
      sponsor_preferred_name: 'Age at Baseline Rule 1',
      order: 1,
      definition: 'Age based on BirthDate and Baseline Visit Date',
    },
    {
      term_uid: 'CTTerm_AGE_BL_2',
      sponsor_preferred_name: 'Age at Baseline Rule 2',
      order: 2,
      definition: 'Age based on BirthDate and Date of Randomisation Visit',
    },
  ],
  AGE_GRP_RL: [
    {
      term_uid: 'CTTerm_AGE_GRP_DECIMAL',
      sponsor_preferred_name: 'Age with 1 decimal digit',
      order: 1,
      definition: 'Age with 1 decimal digit',
    },
  ],
}

export const libraryHandlers = [
  {
    method: 'GET',
    regex: /^\/ct\/codelists\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(CODELISTS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/ct\/terms\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(TERMS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/ct\/codelists\/terms\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(CODELIST_TERMS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activities\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(ACTIVITIES_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activity-instances\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(ACTIVITY_INSTANCES_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activity-groups\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(ACTIVITY_GROUPS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activity-sub-groups\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(ACTIVITY_SUBGROUPS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/activity-item-classes\/table-schema$/,
    respond: ({ clone }) => ({
      data: clone(ACTIVITY_ITEM_CLASSES_TABLE_SCHEMA),
    }),
  },
  {
    method: 'GET',
    regex: /^\/dictionaries\/terms\/table-schema$/,
    respond: ({ clone }) => ({ data: clone(DICTIONARY_TERMS_TABLE_SCHEMA) }),
  },
  {
    method: 'GET',
    regex: /^\/dictionaries\/substances\/table-schema$/,
    respond: ({ clone }) => ({
      data: clone(DICTIONARY_SUBSTANCES_TABLE_SCHEMA),
    }),
  },
  {
    // The study compound form requires the compound's preferred alias, and
    // the schema walker returns false for is_preferred_synonym, so without
    // this the form cannot get past its compound step.
    method: 'GET',
    regex: /^\/concepts\/compound-aliases$/,
    respond: ({ params }) => {
      const compoundUid =
        parseFilters(params).compound_uid?.v?.[0] ?? 'Compound_000001'
      const items = [
        {
          uid: 'CompoundAlias_000001',
          name: 'Demo compound alias',
          name_sentence_case: 'demo compound alias',
          is_preferred_synonym: true,
          compound: { uid: compoundUid, name: 'Demo compound' },
          library_name: 'Sponsor',
          status: 'Final',
          version: '1.0',
          possible_actions: ['new_version'],
        },
      ]
      return { data: { items, total: items.length, page: 1, size: 0 } }
    },
  },
  {
    method: 'GET',
    regex: /^\/activity-instance-classes$/,
    respond: ({ clone, params }) => {
      const filters = parseFilters(params)
      let items = ACTIVITY_INSTANCE_CLASSES
      const nameFilter = filters.name?.v
      if (Array.isArray(nameFilter) && nameFilter.length) {
        items = items.filter((item) => nameFilter.includes(item.name))
      }
      const uidFilter = filters.uid?.v
      if (Array.isArray(uidFilter) && uidFilter.length) {
        items = items.filter((item) => uidFilter.includes(item.uid))
      }
      return {
        data: clone({
          items,
          total: items.length,
          page: 1,
          size: items.length,
        }),
      }
    },
  },
  {
    method: 'GET',
    regex: /^\/ct\/catalogues$/,
    respond: ({ clone }) => ({ data: clone(CT_CATALOGUES) }),
  },
  {
    method: 'GET',
    regex: /^\/feature-flags$/,
    respond: ({ clone, params }) => {
      const includeRetired =
        params?.include_retired === true ||
        params?.include_retired === 'true' ||
        params?.include_deprecated === true ||
        params?.include_deprecated === 'true'
      const flags = includeRetired
        ? DEMO_FEATURE_FLAGS
        : DEMO_FEATURE_FLAGS.filter((flag) => flag.status === 'Final')
      return { data: clone(flags) }
    },
  },
  {
    method: 'GET',
    regex: /^\/feature-flags\/audit-trail$/,
    respond: ({ clone, params }) => {
      const pageNumber = Math.max(Number(params?.page_number) || 1, 1)
      const pageSize = Math.max(Number(params?.page_size ?? 10) || 0, 0)
      const versions = DEMO_FEATURE_FLAGS.filter(
        (flag) => !params?.section || flag.section === params.section
      )
        .flatMap((flag) => getDemoFeatureFlagVersions(flag))
        .sort((a, b) => {
          const byDate = String(b.start_date).localeCompare(
            String(a.start_date)
          )
          return byDate || a.uid.localeCompare(b.uid)
        })
      const items = pageSize
        ? versions.slice((pageNumber - 1) * pageSize, pageNumber * pageSize)
        : versions
      const withTotal =
        params?.total_count === true || params?.total_count === 'true'
      return {
        data: clone({
          items,
          total: withTotal ? versions.length : 0,
          page: pageNumber,
          size: pageSize,
        }),
      }
    },
  },
  {
    method: 'GET',
    regex: /^\/feature-flags\/(?<uid>[^/]+)\/versions$/,
    respond: ({ routeParams, clone }) => {
      const flag = findDemoFeatureFlag(routeParams.uid)
      if (!flag) {
        return { status: 404, data: { message: 'Feature flag not found' } }
      }
      return { data: clone(getDemoFeatureFlagVersions(flag)) }
    },
  },
  {
    method: 'PATCH',
    regex: /^\/feature-flags\/(?<uid>[^/]+)$/,
    respond: ({ routeParams, data, clone }) => {
      const flag = findDemoFeatureFlag(routeParams.uid)
      if (!flag) {
        return { status: 404, data: { message: 'Feature flag not found' } }
      }
      if (flag.status !== 'Final') {
        return {
          status: 400,
          data: { message: 'Only Final feature flags can be updated.' },
        }
      }
      const changes = []
      if (
        data &&
        typeof data.enabled === 'boolean' &&
        data.enabled !== flag.enabled
      ) {
        flag.enabled = data.enabled
        changes.push('enabled')
      }
      if (data?.section && data.section !== flag.section) {
        flag.section = data.section
        changes.push('section')
      }
      if (data?.feature && data.feature !== flag.feature) {
        flag.feature = data.feature
        changes.push('feature')
      }
      if (data && Object.prototype.hasOwnProperty.call(data, 'description')) {
        const nextDescription = data.description ?? null
        const currentDescription = flag.description ?? null
        if (nextDescription !== currentDescription) {
          flag.description = nextDescription
          changes.push('description')
        }
      }
      if (changes.length > 0) {
        flag.version = bumpMinorVersion(flag.version)
        recordDemoFeatureFlagVersion(flag, {
          change_description:
            data?.change_description ?? `Updated ${changes.join(', ')}`,
          changes,
        })
      }
      return { data: clone(flag) }
    },
  },
  {
    method: 'DELETE',
    regex: /^\/feature-flags\/(?<uid>[^/]+)\/activations$/,
    respond: ({ routeParams, clone }) => {
      const flag = findDemoFeatureFlag(routeParams.uid)
      if (!flag) {
        return { status: 404, data: { message: 'Feature flag not found' } }
      }
      if (flag.status !== 'Final') {
        return {
          status: 400,
          data: { message: 'Only Final feature flags can be inactivated.' },
        }
      }
      // Lifecycle only — do not change enabled
      flag.status = 'Retired'
      return { status: 200, data: clone(flag) }
    },
  },
  {
    method: 'POST',
    regex: /^\/feature-flags\/(?<uid>[^/]+)\/activations$/,
    respond: ({ routeParams, clone }) => {
      const flag = findDemoFeatureFlag(routeParams.uid)
      if (!flag) {
        return { status: 404, data: { message: 'Feature flag not found' } }
      }
      if (flag.status !== 'Retired') {
        return {
          status: 400,
          data: { message: 'Only Retired feature flags can be reactivated.' },
        }
      }
      // Lifecycle only — do not change enabled
      flag.status = 'Final'
      return { status: 200, data: clone(flag) }
    },
  },
  {
    method: 'GET',
    regex: /^\/system\/information$/,
    respond: ({ specInfo }) => ({
      data: {
        api_version: specInfo?.version
          ? `mock backend based on OpenAPI specification ${specInfo.version}`
          : 'mock backend',
        db_version: 'mocked — no database',
        db_name: 'mocked',
        build_id: 'demo',
      },
    }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activities\/(?<uid>[^/]+)$/,
    respond: ({ routeParams }) => ({ data: buildActivity(routeParams.uid) }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activities\/(?<uid>[^/]+)\/overview$/,
    respond: ({ routeParams }) => ({
      data: buildActivityOverview(routeParams.uid),
    }),
  },
  {
    method: 'GET',
    regex:
      /^\/concepts\/activities\/activities\/(?<uid>[^/]+)\/overview\.cosmos$/,
    respond: () => ({ data: '# demo cosmos\n' }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activity-item-classes\/(?<uid>[^/]+)\/overview$/,
    respond: ({ routeParams }) => ({
      data: buildActivityItemClassOverview(routeParams.uid),
    }),
  },
  {
    // GroupOverview.vue calls `/details` first; the spec response is
    // ActivityGroupDetail, but the happy-path code sets `subgroups: null` on
    // the resulting overview which trips a TDZ bug in
    // GroupOverview.vue's immediate-watcher. Returning 404 routes the view
    // through its fallback to `/overview`, which surfaces a non-null
    // `subgroups` array (see buildGroupOverview).
    method: 'GET',
    regex: /^\/concepts\/activities\/activity-groups\/(?<uid>[^/]+)\/details$/,
    respond: () => ({ status: 404, data: { message: 'Use /overview' } }),
  },
  {
    method: 'GET',
    regex: /^\/concepts\/activities\/activity-groups\/(?<uid>[^/]+)\/overview$/,
    respond: ({ routeParams }) => ({
      data: buildGroupOverview(routeParams.uid),
    }),
  },
  {
    method: 'GET',
    regex:
      /^\/concepts\/activities\/activity-groups\/(?<uid>[^/]+)\/overview\.cosmos$/,
    respond: () => ({ data: '# demo cosmos\n' }),
  },
  {
    // CodelistTermDetail renders a router-link per parent/child term using
    // `attributes.term_uid`. The schema walker emits placeholder values that
    // can be missing/empty, which trips Vue Router's required-param check
    // and floods console.error. The page handles an empty list cleanly, so
    // hand-mock it that way.
    method: 'GET',
    regex: /^\/ct\/terms\/(?<uid>[^/]+)\/parents$/,
    respond: ({ routeParams }) => ({
      data: { term_uid: routeParams.uid, parents: [], children: [] },
    }),
  },
  {
    // app store boot calls preferencesApi.getUserPreferences() and reads
    // resp.data.preferences. Empty maps are fine — applyPreferences() falls
    // back to hardcoded defaults for missing keys.
    method: 'GET',
    regex: /^\/user-preferences$/,
    respond: () => ({
      data: { preferences: {}, overrides: {}, metadata: {} },
    }),
  },
  {
    method: 'PATCH',
    regex: /^\/user-preferences$/,
    respond: ({ data }) => ({
      data: { preferences: data ?? {}, overrides: {}, metadata: {} },
    }),
  },
  {
    // NSV form needs a SEMTCDT option named "CT Term", and the Age Rules tab
    // needs rules with definitions. Other term queries (criteria/footnote
    // breadcrumbs, sponsor tables) stay on the walker.
    method: 'GET',
    regex: /^\/ct\/codelists\/terms$/,
    respond: ({ params }) => {
      const items = DEMO_CODELIST_TERMS[params?.codelist_submission_value]
      if (!items) return undefined
      return {
        data: {
          items: items.map((item) => ({
            order: null,
            library_name: 'Sponsor',
            sponsor_preferred_name_sentence_case: item.sponsor_preferred_name,
            concept_id: null,
            nci_preferred_name: null,
            name_date: '2026-01-01T10:00:00Z',
            name_status: 'Final',
            attributes_date: '2026-01-01T10:00:00Z',
            attributes_status: 'Final',
            start_date: '2026-01-01T10:00:00Z',
            end_date: null,
            submission_value: item.sponsor_preferred_name,
            ...item,
          })),
          total: items.length,
          page: 1,
          size: items.length,
        },
      }
    },
  },
]
