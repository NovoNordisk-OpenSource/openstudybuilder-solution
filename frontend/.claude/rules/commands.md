# Development Commands

## Start Development Server
```bash
npm run dev
npm run dev -- --port 5174 --api-port 8001   # e.g. in a second worktree
```
Starts the Vite dev server with hot-reload at http://localhost:5173 (default).

- `--port` fails if the port is busy (no silent fallback to another port).
- `--api-port` points `API_BASE_URL` in the dev-served `/config.json` at the matching API
  (`uv run poe dev --port 8001`). Other arguments are forwarded to Vite; `dev:demo` accepts the same flags.

## Build for Production
```bash
npm run build              # Standard build
npm run build:dev          # Build with dev mode
npm run build:staging      # Build with staging mode
```

## Testing
```bash
npm run test:smoke         # Playwright end-to-end smoke tests
npm run test:smoke:headed  # ...with a visible browser
npm run test:smoke:ui      # ...in Playwright's interactive UI mode
npm run test:fixtures      # node --test over tests/fixtures/*.test.mjs
```
- Tests live in `tests/`: `tests/smoke/` (Playwright specs + helpers) and `tests/fixtures/`
- Playwright config: `tests/smoke/playwright.config.js`
- Run a single smoke test: `npx playwright test --config tests/smoke/playwright.config.js -g "test name"`
- `test:smoke` runs `build:demo` first, so it is slow — it builds the demo bundle before the browser starts

The fixture suite uses Node's built-in test runner for unit tests and demo response contract checks. Contract checks cover supported codelist query variants and skip explicit delegation to the schema walker, not null responses.

### Request contract check (smoke suite)
Smoke specs import `test` and `expect` from `tests/smoke/helpers/test.js`, not from `@playwright/test`. Its auto fixture records every request sent through the demo backend and checks it against `api/openapi.json` once the test body finishes. Any violation fails the test that caused it. The checks are:
- the method and path match an operation;
- query parameters are declared, required ones are present, and values parse as the declared type or enum (as axios puts them on the wire, so `key[]=` array names count as unknown);
- a JSON body matches the request schema, and has no properties the schema does not declare. The API's Pydantic models drop undeclared fields silently, so a misspelled field would otherwise go unnoticed.

The validator is `tests/shared/openapiContract.mjs`, shared with `handlers-vs-spec.test.mjs`; its unit tests are in `tests/fixtures/requestContract.test.mjs`. Only the main API instance is covered: `repositoryExtensions.js` and `repositoryStandardsImport.js` bypass the demo backend.

The check only sees requests a spec makes, so request bodies are covered by the `form-save-*.smoke.spec.js` specs, which fill in and save forms. Their helpers (picking the first dropdown option, walking a stepper, finding the recorded write) are in `tests/smoke/helpers/forms.js`. The demo backend synthesizes every list, so the first option is always a valid pick; where a form needs data the schema walker cannot produce (a preferred alias, real data type names, a 207 batch response), add a handler in `src/demo/fixtures/`.

A deliberate or not-yet-fixed violation goes in `tests/smoke/request-contract-known-violations.json` as `{ method, pathTemplate, rule, pointer?, reason }` (leave out `pointer` to cover the whole rule). Remove the entry in the PR that fixes it. Entries not seen during a full run are listed as a warning at the end.

**There is no active Jest/Vitest setup.** Jest is not installed and there is no `test:unit` script; `frontend/jest.config.js` is an unremoved leftover from a previous setup (it references an uninstalled `@vue/cli-plugin-unit-jest` preset and a `tests/unit/` directory that does not exist). Do not write Jest tests and do not add `npm run test:unit` back to this file. Component-level coverage currently happens through the smoke suite.

## Code Quality
```bash
npm run lint               # Run ESLint with auto-fix
npm run lint:staged        # Lint only staged files (used by pre-commit hooks)
npm run format             # Run Prettier on all files
npm run format:staged      # Format only staged files
```

## Other Utilities
```bash
node scripts/updateApiFields.js # Extract API field translations from OpenAPI spec
npm run build-sbom              # Generate software bill of materials
```
