/**
 * Title to display for an Activity Item Class.
 *
 * `label` is optional on Activity Item Classes and most of them have none, so
 * fall back to the (always set) `name` rather than showing an empty title.
 */
export function getActivityItemClassTitle(activityItemClass) {
  return activityItemClass?.label || activityItemClass?.name || ''
}
