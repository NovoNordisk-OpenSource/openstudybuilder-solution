import libConstants from '@/constants/libraries'
import numericValuesWithUnit from '@/api/concepts/numericValuesWithUnit'
import { useI18n } from 'vue-i18n'
import { notificationHub } from '@/plugins/notificationHub'

export function useNumericValues() {
  const { t } = useI18n()

  const hasNumericValue = (value) =>
    value !== undefined &&
    value !== null &&
    !(typeof value === 'string' && value.trim() === '')

  const validateNumericValue = (value) => {
    const isNumericInput =
      typeof value === 'number' ||
      (typeof value === 'string' &&
        /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(value.trim()))

    if (!isNumericInput || !Number.isFinite(Number(value))) {
      const msg = t('_errors.finite_numeric_value')
      notificationHub.add({ msg, type: 'error', timeout: 0 })
      throw new TypeError(msg)
    }
  }

  const createNumericValuePayload = (item) => {
    validateNumericValue(item?.value)
    return {
      ...item,
      value: Number(item.value),
      library_name: libConstants.LIBRARY_SPONSOR,
    }
  }

  const createNumericValue = async (item) => {
    const payload = createNumericValuePayload(item)
    const resp = await numericValuesWithUnit.create(payload)
    return resp.data.uid
  }

  const createNumericValues = async (items) => {
    const completeItems = []
    for (const item of items) {
      if (!hasNumericValue(item.value)) {
        continue
      }
      // Validate even without a unit; only genuinely incomplete entries are optional.
      validateNumericValue(item.value)
      if (item.unit_definition_uid) {
        completeItems.push(item)
      }
    }

    // Check all local values before creating any concepts.
    const result = []
    for (const item of completeItems) {
      result.push(await createNumericValue(item))
    }
    return result
  }
  return {
    createNumericValue,
    createNumericValues,
    createNumericValuePayload,
    hasNumericValue,
  }
}
