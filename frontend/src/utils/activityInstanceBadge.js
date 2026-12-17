// Actions menu badge shown when a study selection is pinned to an activity
// instance version that has since been superseded by a newer Final version
export function activityInstanceBadge(item, t) {
  if (!item.is_activity_instance_updated) return undefined
  return {
    color: 'error',
    icon: 'mdi-bell-outline',
    tooltip: t('_global.activity_instance_updated_tooltip'),
  }
}
