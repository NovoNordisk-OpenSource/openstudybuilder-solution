export function cohortWithValue(conflict) {
  return conflict.data_response_value_name
    ? `${conflict.cohort_name} (${conflict.data_response_value_name})`
    : conflict.cohort_name
}
