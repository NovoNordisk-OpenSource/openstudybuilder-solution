/**
 * Hand-tuned demo fixtures for the studies slice.
 *
 * Each handler entry: { method, regex, respond(ctx) }
 * Handlers take precedence over generated fixtures and can read/write
 * `ctx.state` (persisted in localStorage by the mock backend).
 *
 * Add more handlers here as demo coverage gaps are found.
 */

const DEMO_STUDIES = [
  {
    uid: 'Study_000001',
    study_parent_part: null,
    study_subpart_uids: [],
    possible_actions: ['lock', 'release', 'delete'],
    current_metadata: {
      identification_metadata: {
        study_number: '001',
        subpart_id: null,
        study_acronym: 'DEMO-001',
        study_subpart_acronym: null,
        project_number: 'P-001',
        project_name: 'Demo Project',
        clinical_programme_name: 'Demo Programme',
        study_id: 'P-001-001',
        registry_identifiers: {},
        // Opens the epoch lag time gate for the lag history smoke test.
        migrated_study_indicator: true,
      },
      version_metadata: {
        study_status: 'DRAFT',
        version_number: null,
        version_timestamp: '2026-01-15T10:00:00Z',
        version_author: 'demo-user',
        version_description: null,
        locked_version_number: null,
      },
      study_description: {
        study_title: 'Demo Study 001 — A Phase II Trial',
        study_short_title: 'DEMO-001',
      },
      study_population: {},
      // Stored terms carry no definition, like the real API
      high_level_study_design: {
        age_at_baseline_rule_code: {
          term_uid: 'CTTerm_AGE_BL_1',
          sponsor_preferred_name: 'Age at Baseline Rule 1',
          date_conflict: false,
        },
        age_group_rule_code: {
          term_uid: 'CTTerm_AGE_GRP_DECIMAL',
          sponsor_preferred_name: 'Age with 1 decimal digit',
          date_conflict: false,
        },
      },
      study_intervention: {},
    },
    study_number: '001',
    study_id: 'P-001-001',
    study_acronym: 'DEMO-001',
    project_number: 'P-001',
    project_name: 'Demo Project',
    status: 'DRAFT',
    latest_locked_version: null,
    latest_released_version: null,
  },
  {
    uid: 'Study_000002',
    study_parent_part: null,
    study_subpart_uids: [],
    possible_actions: ['lock', 'release', 'delete'],
    current_metadata: {
      identification_metadata: {
        study_number: '002',
        subpart_id: null,
        study_acronym: 'DEMO-002',
        study_subpart_acronym: null,
        project_number: 'P-001',
        project_name: 'Demo Project',
        clinical_programme_name: 'Demo Programme',
        study_id: 'P-001-002',
        registry_identifiers: {},
      },
      version_metadata: {
        study_status: 'RELEASED',
        version_number: '1.0',
        version_timestamp: '2026-02-20T12:00:00Z',
        version_author: 'demo-user',
        version_description: 'Initial release',
        locked_version_number: null,
      },
      study_description: {
        study_title: 'Demo Study 002 — A Phase III Confirmatory Study',
        study_short_title: 'DEMO-002',
      },
      study_population: {},
      high_level_study_design: {},
      study_intervention: {},
    },
    study_number: '002',
    study_id: 'P-001-002',
    study_acronym: 'DEMO-002',
    project_number: 'P-001',
    project_name: 'Demo Project',
    status: 'RELEASED',
    latest_locked_version: null,
    latest_released_version: {
      version_number: '1.0',
      change_description: 'Initial release',
    },
  },
]

function findStudy(uid) {
  return DEMO_STUDIES.find((s) => s.uid === uid)
}

const DEMO_VISITS = [
  {
    uid: 'StudyVisit_001',
    short: 'V1',
    epoch: 'Screening',
    day: -7,
    window: '-1/+1',
  },
  {
    uid: 'StudyVisit_002',
    short: 'V2',
    epoch: 'Treatment',
    day: 1,
    window: '0/+0',
  },
  {
    uid: 'StudyVisit_003',
    short: 'V3',
    epoch: 'Treatment',
    day: 28,
    window: '-2/+2',
  },
  {
    uid: 'StudyVisit_004',
    short: 'V4',
    epoch: 'Follow-up',
    day: 56,
    window: '-3/+3',
  },
]

const cell = (text, extra = {}) => ({ text, span: 1, ...extra })
const ref = (uid, type) => ({ uid, type })

function buildDemoFlowchart() {
  const visits = DEMO_VISITS

  const epochRow = {
    cells: [
      cell(''),
      ...visits.map((v, i) => {
        const sameAsPrev = i > 0 && visits[i - 1].epoch === v.epoch
        return sameAsPrev
          ? cell('')
          : cell(v.epoch, {
              refs: [ref(`StudyEpoch_${v.epoch}`, 'StudyEpoch')],
            })
      }),
    ],
    hide: false,
  }
  const visitRow = {
    cells: [
      cell(''),
      ...visits.map((v) => cell(v.short, { refs: [ref(v.uid, 'StudyVisit')] })),
    ],
    hide: false,
  }
  const dayRow = {
    cells: [cell('Study day'), ...visits.map((v) => cell(String(v.day)))],
    hide: false,
  }
  const windowRow = {
    cells: [cell('Visit window (days)'), ...visits.map((v) => cell(v.window))],
    hide: false,
  }

  // Two SoA groups, so the protocol view's row reordering has a subtree to move (see
  // src/utils/protocolSoaDrag.js). Each heading carries BOTH the study-selection ref and the
  // library ref, in that order, exactly as _get_soa_group_cell / _get_activity_group_cell /
  // _get_activity_subgroup_cell do — the reorder keys read the library one.
  // `level` mirrors TableRow.level; `schedule` is one flag per visit, true = scheduled.
  const soaGroups = [
    {
      name: 'GENERAL',
      uid: 'StudySoAGroup_001',
      termUid: 'CTTerm_SOA_GENERAL',
      groups: [
        {
          name: 'Eligibility',
          uid: 'StudyActivityGroup_001',
          libraryUid: 'ActivityGroup_001',
          subGroups: [
            {
              name: 'Inclusion / Exclusion',
              uid: 'StudyActivitySubGroup_001',
              libraryUid: 'ActivitySubGroup_001',
              activities: [
                {
                  uid: 'StudyActivity_001',
                  name: 'Informed Consent',
                  schedule: [true, false, false, false],
                },
                {
                  uid: 'StudyActivity_002',
                  name: 'Demographics',
                  schedule: [true, true, false, false],
                },
                {
                  uid: 'StudyActivity_003',
                  name: 'Vital Signs',
                  schedule: [true, true, true, true],
                },
              ],
            },
          ],
        },
      ],
    },
    {
      name: 'SAFETY',
      uid: 'StudySoAGroup_002',
      termUid: 'CTTerm_SOA_SAFETY',
      groups: [
        {
          name: 'Adverse Events',
          uid: 'StudyActivityGroup_002',
          libraryUid: 'ActivityGroup_002',
          subGroups: [
            {
              name: 'Renal',
              uid: 'StudyActivitySubGroup_002',
              libraryUid: 'ActivitySubGroup_002',
              activities: [
                {
                  uid: 'StudyActivity_004',
                  name: 'Acute Kidney Injury',
                  schedule: [false, true, true, false],
                },
              ],
            },
          ],
        },
      ],
    },
  ]

  const headingRow = (text, style, level, order, refs) => ({
    cells: [cell(text, { style, refs }), ...visits.map(() => cell(''))],
    hide: false,
    order,
    level,
  })

  const activityRow = (activity, order) => ({
    cells: [
      cell(activity.name, {
        style: 'activity',
        refs: [
          ref(activity.uid, 'StudyActivity'),
          ref(activity.uid.replace('Study', ''), 'Activity'),
        ],
      }),
      ...activity.schedule.map((scheduled, vi) =>
        scheduled
          ? cell('X', {
              refs: [
                ref(
                  `StudyActivitySchedule_${activity.uid}_${vi + 1}`,
                  'StudyActivitySchedule'
                ),
              ],
            })
          : cell('')
      ),
    ],
    hide: false,
    order,
    level: 4,
  })

  const bodyRows = soaGroups.flatMap((soaGroup, si) => [
    headingRow(soaGroup.name, 'soaGroup', 1, si + 1, [
      ref(soaGroup.uid, 'StudySoAGroup'),
      ref(soaGroup.termUid, 'CTTerm'),
    ]),
    ...soaGroup.groups.flatMap((group, gi) => [
      headingRow(group.name, 'group', 2, gi + 1, [
        ref(group.uid, 'StudyActivityGroup'),
        ref(group.libraryUid, 'ActivityGroup'),
      ]),
      ...group.subGroups.flatMap((subGroup, sgi) => [
        headingRow(subGroup.name, 'subGroup', 3, sgi + 1, [
          ref(subGroup.uid, 'StudyActivitySubGroup'),
          ref(subGroup.libraryUid, 'ActivitySubGroup'),
        ]),
        ...subGroup.activities.map((a, ai) => activityRow(a, ai + 1)),
      ]),
    ]),
  ])

  return {
    rows: [epochRow, visitRow, dayRow, windowRow, ...bodyRows],
    footnotes: null,
    num_header_rows: 4,
    num_header_cols: 1,
    title: null,
    id: null,
  }
}

function applyOverrides(study, overrides) {
  if (!overrides) return study
  return { ...study, ...overrides }
}

function findStudyMerged(uid, state, clone) {
  const base = findStudy(uid)
  if (!base) return null
  return applyOverrides(clone(base), state.studyOverrides?.[uid])
}

/** The flag that shows or hides a row of each study selection type, as in the API. */
const DEMO_VISIBILITY_FLAGS = {
  StudySoAGroup: 'show_soa_group_in_protocol_flowchart',
  StudyActivityGroup: 'show_activity_group_in_protocol_flowchart',
  StudyActivitySubGroup: 'show_activity_subgroup_in_protocol_flowchart',
  StudyActivity: 'show_activity_in_protocol_flowchart',
}

/**
 * The API's show_*_in_protocol_flowchart flags, without the roll-up of check marks the API does:
 * a row is flagged `hide` when its flag is off (only that row, not the rows beneath it). The demo
 * study shows every row until a flag is set. Only the Protocol SoA hides rows: they are removed
 * there, unless `includeHidden`, and the other layouts show them all.
 */
function applyDemoVisibility(table, flags, { layout, includeHidden }) {
  const protocol = (layout ?? 'protocol') === 'protocol'
  const rows = table.rows.map((row, i) => {
    if (i < table.num_header_rows) return row
    const refs = (row.cells[0].refs ?? []).filter(
      (ref) => ref.type in DEMO_VISIBILITY_FLAGS
    )
    const hide =
      protocol &&
      refs.length > 0 &&
      refs.every((ref) => flags[ref.uid] === false)
    return hide ? { ...row, hide: true } : row
  })
  return {
    ...table,
    rows: includeHidden ? rows : rows.filter((row) => !row.hide),
  }
}

const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }
const escapeHtml = (text) =>
  String(text ?? '').replace(/[&<>"]/g, (char) => HTML_ESCAPES[char])

/** The uid attributes of a cell, numbered when several, as the API's _object_attrs. */
function demoObjectAttrs(refs) {
  return (refs ?? [])
    .map((ref, i) => {
      const suffix = refs.length > 1 ? `-${i}` : ''
      return (
        ` object-type${suffix}="${escapeHtml(ref.type)}"` +
        ` object-uid${suffix}="${escapeHtml(ref.uid)}"`
      )
    })
    .join('')
}

/**
 * The flowchart as the API's tables_to_html renders it, without footnotes: with `includeUids` the
 * uids of the cells and the levels of the body rows, and hidden body rows with `soa-row-hidden`.
 */
function demoFlowchartHtml(table, includeUids) {
  const renderRow = (row, rowIndex) => {
    const header = rowIndex < table.num_header_rows
    const cells = row.cells.map((cell, cellIndex) => {
      if (cell.span === 0) return ''
      const tag = header || cellIndex < table.num_header_cols ? 'th' : 'td'
      const style = cell.style ? ` class="${escapeHtml(cell.style)}"` : ''
      const span = cell.span > 1 ? ` colspan="${cell.span}"` : ''
      const uids = includeUids ? demoObjectAttrs(cell.refs) : ''
      const text = String(cell.text ?? '')
        .split('\n')
        .map(escapeHtml)
        .join('<br/>')
      return `<${tag}${style}${span}${uids}>${text}</${tag}>`
    })
    const level =
      includeUids && !header && row.level != null
        ? ` object-level="${row.level}"`
        : ''
    const hidden = !header && row.hide ? ' class="soa-row-hidden"' : ''
    return `<tr${level}${hidden}>${cells.join('')}</tr>`
  }
  const rows = table.rows.map(renderRow)
  return (
    `<table><thead>${rows.slice(0, table.num_header_rows).join('')}</thead>` +
    `<tbody>${rows.slice(table.num_header_rows).join('')}</tbody></table>`
  )
}

function protocolSoaStateOf(state, studyUid) {
  state.protocolSoa ??= {}
  return (state.protocolSoa[studyUid] ??= {})
}

function visibilityFlagsOf(state, studyUid) {
  return (protocolSoaStateOf(state, studyUid).visibilityFlags ??= {})
}

function demoFlowchart(state, studyUid, params) {
  return applyDemoVisibility(
    buildDemoFlowchart(),
    visibilityFlagsOf(state, studyUid),
    { layout: params.layout, includeHidden: params.include_hidden }
  )
}

function customRowsOf(state, studyUid) {
  return (protocolSoaStateOf(state, studyUid).customRows ??= [])
}

// Two epoch versions that differ only in the lag time unit — the schema-walked
// placeholders repeat one value per version, so they cannot show that a
// unit-only edit is a change.
const DEMO_EPOCH_VERSIONS = [
  ['weeks', '2026-02-01T10:00:00Z', null, ['ae_lag_time_unit_name']],
  ['days', '2026-01-01T10:00:00Z', '2026-02-01T10:00:00Z', []],
].map(([unit, startDate, endDate, changes]) => ({
  uid: 'StudyEpoch_000001',
  study_uid: 'Study_000001',
  order: 1,
  epoch_name: 'Screening',
  epoch_type_name: 'Screening',
  epoch_ctterm: {
    term_uid: 'CTTerm_000001',
    sponsor_preferred_name: 'Screening',
  },
  epoch_type_ctterm: {
    term_uid: 'CTTerm_000002',
    sponsor_preferred_name: 'Screening',
  },
  epoch_subtype_ctterm: {
    term_uid: 'CTTerm_000003',
    sponsor_preferred_name: 'Screening',
  },
  start_rule: 'Informed consent signed',
  end_rule: 'Randomisation',
  description: 'Screening epoch',
  study_visit_count: 2,
  ae_lag_time: 32,
  ae_lag_time_unit_uid: unit === 'days' ? 'UNIT_DAYS' : 'UNIT_WEEKS',
  ae_lag_time_unit_name: unit,
  hypo_lag_time: 7,
  hypo_lag_time_unit_uid: 'UNIT_DAYS',
  hypo_lag_time_unit_name: 'days',
  ce_lag_time: 2,
  ce_lag_time_unit_uid: 'UNIT_WEEKS',
  ce_lag_time_unit_name: 'weeks',
  color_hash: '#A5D6A7',
  change_type: changes.length ? 'Edit' : 'Create',
  author_username: 'demo-user',
  start_date: startDate,
  end_date: endDate,
  status: 'Draft',
  possible_actions: endDate === null ? ['edit', 'delete'] : [],
  changes,
}))

export const studyHandlers = [
  {
    method: 'GET',
    regex:
      /^\/studies\/(?<uid>[^/]+)\/study-epochs\/(?<epochUid>[^/]+)\/audit-trail$/,
    respond: ({ clone }) => ({ data: clone(DEMO_EPOCH_VERSIONS) }),
  },
  {
    method: 'GET',
    regex: /^\/studies\/list$/,
    respond: ({ state, clone }) => ({
      data: DEMO_STUDIES.map((s) =>
        applyOverrides(clone(s), state.studyOverrides?.[s.uid])
      ),
    }),
  },
  {
    method: 'GET',
    regex: /^\/studies$/,
    respond: ({ state, clone }) => {
      const items = DEMO_STUDIES.map((s) =>
        applyOverrides(clone(s), state.studyOverrides?.[s.uid])
      )
      return {
        data: { items, total: items.length, page: 1, size: 10 },
      }
    },
  },
  {
    method: 'GET',
    regex: /^\/studies\/template$/,
    respond: () => ({ data: null }),
  },
  {
    method: 'GET',
    regex: /^\/studies\/(?<uid>[^/]+)$/,
    respond: ({ routeParams, state, clone }) => {
      const study = findStudyMerged(routeParams.uid, state, clone)
      if (!study) return { status: 404, data: { message: 'Study not found' } }
      return { data: study }
    },
  },
  {
    method: 'PATCH',
    regex: /^\/studies\/(?<uid>[^/]+)$/,
    respond: ({ routeParams, data, state, persist, clone }) => {
      const base = findStudy(routeParams.uid)
      if (!base) return { status: 404, data: { message: 'Study not found' } }
      state.studyOverrides ??= {}
      state.studyOverrides[routeParams.uid] = {
        ...(state.studyOverrides[routeParams.uid] ?? {}),
        ...data,
      }
      persist()
      return {
        data: applyOverrides(
          clone(base),
          state.studyOverrides[routeParams.uid]
        ),
      }
    },
  },
  {
    // SoA flowchart. The UI reads rows[num_header_rows - 3..-1].cells, so we
    // need at least 4 header rows (epoch / visit / day / window) to keep the
    // soaVisitRow/soaDayRow/soaWindowRow computeds well-defined. Body rows
    // walk SoA group → group → subgroup → activities; activity rows must
    // carry visit-aligned schedule cells so currentSelectionMatrix populates.
    method: 'GET',
    regex: /^\/studies\/(?<uid>[^/]+)\/flowchart$/,
    respond: ({ routeParams, params, state }) => ({
      data: demoFlowchart(state, routeParams.uid, params),
    }),
  },
  {
    method: 'GET',
    regex: /^\/studies\/(?<uid>[^/]+)\/flowchart\.html$/,
    respond: ({ routeParams, params, state }) => ({
      data: demoFlowchartHtml(
        demoFlowchart(state, routeParams.uid, params),
        params.include_uids
      ),
    }),
  },
  // The show_*_in_protocol_flowchart flag of a study selection, remembered so the Protocol SoA
  // follows it across a reload. The response itself is left to the schema walker.
  {
    method: 'PATCH',
    regex:
      /^\/studies\/(?<uid>[^/]+)\/(?:study-soa-groups|study-activity-groups|study-activity-subgroups|study-activities)\/(?<selectionUid>[^/]+)$/,
    respond: ({ routeParams, data, state, persist }) => {
      const field = Object.values(DEMO_VISIBILITY_FLAGS).find(
        (name) => typeof data?.[name] === 'boolean'
      )
      if (field) {
        visibilityFlagsOf(state, routeParams.uid)[routeParams.selectionUid] =
          data[field]
        persist()
      }
      return undefined
    },
  },
  // Protocol SoA row order and custom rows. Stateful, so a change survives a reload.
  // The row order is stored only, the demo table does not follow it.
  {
    method: 'PUT',
    regex: /^\/studies\/(?<uid>[^/]+)\/protocol-soa-row-order$/,
    respond: ({ routeParams, data, state, persist }) => {
      const uids = [...new Set(data?.uids ?? [])]
      protocolSoaStateOf(state, routeParams.uid).rowOrder = uids
      persist()
      return { data: { uids } }
    },
  },
  {
    method: 'GET',
    regex: /^\/studies\/(?<uid>[^/]+)\/protocol-soa-custom-rows$/,
    respond: ({ routeParams, state }) => ({
      data: customRowsOf(state, routeParams.uid),
    }),
  },
  {
    method: 'POST',
    regex: /^\/studies\/(?<uid>[^/]+)\/protocol-soa-custom-rows$/,
    respond: ({ routeParams, data, state, persist }) => {
      const rows = customRowsOf(state, routeParams.uid)
      const row = {
        name: '',
        level: 'soaGroup',
        type: 'rollup',
        activity_uids: [],
        ...data,
        uid: `CustomSoaRow_${Date.now()}`,
      }
      rows.unshift(row)
      persist()
      return { status: 201, data: row }
    },
  },
  {
    method: 'PATCH',
    regex:
      /^\/studies\/(?<uid>[^/]+)\/protocol-soa-custom-rows\/(?<rowUid>[^/]+)$/,
    respond: ({ routeParams, data, state, persist }) => {
      const rows = customRowsOf(state, routeParams.uid)
      const index = rows.findIndex((row) => row.uid === routeParams.rowUid)
      if (index === -1) return { status: 404, data: { message: 'Not found' } }
      rows[index] = { ...rows[index], ...data }
      persist()
      return { data: rows[index] }
    },
  },
  {
    method: 'DELETE',
    regex:
      /^\/studies\/(?<uid>[^/]+)\/protocol-soa-custom-rows\/(?<rowUid>[^/]+)$/,
    respond: ({ routeParams, state, persist }) => {
      const rows = customRowsOf(state, routeParams.uid)
      state.protocolSoa[routeParams.uid].customRows = rows.filter(
        (row) => row.uid !== routeParams.rowUid
      )
      persist()
      return { status: 204 }
    },
  },
  {
    // The batch endpoints declare only a 207 response, which the schema walker
    // does not answer, so their saves would fail in demo mode. Answer each
    // operation as the API does when it succeeds.
    method: 'POST',
    regex: /^\/studies\/(?<uid>[^/]+)\/study-branch-arms\/batch$/,
    respond: ({ data }) => ({
      status: 207,
      data: (Array.isArray(data) ? data : []).map(() => ({
        response_code: 201,
        content: null,
      })),
    }),
  },
  {
    method: 'POST',
    regex: /^\/studies\/(?<uid>[^/]+)\/study-other-attributes\/batch$/,
    respond: ({ data }) => ({
      status: 207,
      data: (Array.isArray(data) ? data : []).map((operation) => ({
        response_code: operation.method === 'POST' ? 201 : 200,
        content: null,
      })),
    }),
  },
  {
    // Hand-crafted visits anchored to the mocked 'days' Study Time unit
    method: 'GET',
    regex: /^\/studies\/(?<uid>[^/]+)\/study-visits$/,
    respond: ({ routeParams }) => {
      const visit = {
        uid: 'StudyVisit_000001',
        study_uid: routeParams.uid,
        study_epoch_uid: 'StudyEpoch_000001',
        study_epoch: {
          term_uid: 'StudyEpoch_000001',
          sponsor_preferred_name: 'Screening',
        },
        study_epoch_name: 'Screening',
        visit_class: 'SINGLE_VISIT',
        visit_subclass: 'SINGLE_VISIT',
        visit_type_name: 'Screening',
        visit_type: { term_uid: 'C_VISIT_TYPE_SCREEN', name: 'Screening' },
        visit_contact_mode: { term_uid: 'C_CONTACT_ON_SITE', name: 'On Site' },
        visit_contact_mode_name: 'On Site',
        time_reference: {
          term_uid: 'C_TIMEREF_GLOBAL_ANCHOR',
          name: 'Global anchor visit',
        },
        time_reference_name: 'Global anchor visit',
        time_value: 0,
        time_unit_uid: 'UNIT_DAYS',
        time_unit_name: 'days',
        visit_name: 'Visit 1',
        visit_short_name: 'V1',
        visit_number: 1,
        unique_visit_number: 100,
        visit_sublabel: null,
        visit_sublabel_reference: null,
        visit_window_min: -1,
        visit_window_max: 1,
        visit_window_unit_uid: 'UNIT_DAYS',
        visit_window_unit_name: 'days',
        description: 'Demo screening visit',
        start_rule: null,
        end_rule: null,
        epoch_allocation: {
          term_uid: 'C_EPOCH_ALLOC_CURRENT',
          name: 'Current visit',
        },
        epoch_allocation_name: 'Current visit',
        is_global_anchor_visit: true,
        is_soa_milestone: false,
        show_visit: true,
        study_day_label: 'Day 1',
        study_day_number: 1,
        study_week_label: 'Week 1',
        study_week_number: 1,
        study_duration_days_label: '1 day',
        study_duration_weeks_label: '1 week',
        possible_actions: ['edit', 'delete'],
        author_username: 'demo-user',
        start_date: '2026-01-15T10:00:00Z',
        status: 'Draft',
        version: '0.1',
      }
      return {
        data: { items: [visit], total: 1, page: 1, size: 1 },
      }
    },
  },
  {
    // StudyVisitForm.callbacks() calls units.getBySubset('Study Time'). Without
    // a 'days' entry the form throws "Cannot read properties of undefined
    // (reading 'uid')" when it runs `defaultUnit.uid` on the schema-walked
    // (and therefore non-matching) result. Provide canonical Study Time units.
    method: 'GET',
    regex: /^\/concepts\/unit-definitions$/,
    respond: () => {
      const baseUnit = (uid, name, factor) => ({
        uid,
        name,
        library_name: 'Sponsor',
        status: 'Final',
        version: '1.0',
        start_date: '2026-01-15T10:00:00Z',
        change_description: 'Initial demo seed',
        convertible_unit: true,
        display_unit: true,
        master_unit: false,
        us_conventional_unit: false,
        use_complex_unit_conversion: false,
        template_parameter: false,
        conversion_factor_to_master: factor,
        ct_units: [],
        unit_subsets: [{ term_uid: 'STUDY_TIME', term_name: 'Study Time' }],
        unit_dimension: { term_uid: 'TIME', term_name: 'Time' },
      })
      const TIME_UNITS = [
        baseUnit('UNIT_DAYS', 'days', 86400),
        baseUnit('UNIT_WEEKS', 'weeks', 604800),
      ]
      return {
        data: {
          items: TIME_UNITS,
          total: TIME_UNITS.length,
          page: 1,
          size: TIME_UNITS.length,
        },
      }
    },
  },
  {
    method: 'GET',
    regex: /^\/projects$/,
    respond: () => ({
      data: {
        items: [
          {
            uid: 'Project_000001',
            project_number: 'P-001',
            name: 'Demo Project',
            description: 'Demo project for offline mode',
            clinical_programme: { uid: 'CP_000001', name: 'Demo Programme' },
          },
        ],
        total: 1,
        page: 1,
        size: 10,
      },
    }),
  },
]
