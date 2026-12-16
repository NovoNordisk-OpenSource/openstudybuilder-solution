import { computed } from 'vue'

const NO_LEVELS = []

const kinds = {
  subgroup: {
    ns: 'StudySubgroups',
    factorsPath: 'study-subgroup-factors',
    exportLabel: 'StudySubgroupFactors',
  },
  stratification: {
    ns: 'StudyStratifications',
    factorsPath: 'study-stratification-factors',
    exportLabel: 'StudyStratificationFactors',
  },
}

// Shared helpers of the card and table views of study factors and their levels
export function useFactorLevelView(props) {
  const factorUidKey = `${props.kind}_factor_uid`
  const levelUidKey = `${props.kind}_level_uid`

  // Grouped once per change of the level list instead of on every render
  const levelsByFactor = computed(() => {
    const groups = new Map()
    for (const level of props.levels) {
      const uid = level[factorUidKey]
      if (!groups.has(uid)) groups.set(uid, [])
      groups.get(uid).push(level)
    }
    return groups
  })

  function levelsOf(factor) {
    return levelsByFactor.value.get(factor[factorUidKey]) ?? NO_LEVELS
  }

  return { ...kinds[props.kind], factorUidKey, levelUidKey, levelsOf }
}
