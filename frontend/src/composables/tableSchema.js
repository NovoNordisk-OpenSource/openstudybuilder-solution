import { ref } from 'vue'

// Loads the table schema of a listing once. The schema is null until it is
// loaded, and stays null if loading fails: tables then behave as if they had
// no schema.
export function useTableSchema(fetchSchema) {
  const schema = ref(null)

  fetchSchema()
    .then((resp) => {
      schema.value = resp.data
    })
    .catch(() => {})

  return { schema }
}
