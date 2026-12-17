# Accept disputed npm advisories with better-npm-audit exceptions

## Status

Accepted, 2026-11-18

## Context

Each npm project has an `npm audit` job in the PR checks that fails on any
high or critical advisory. The repository variable `HALT_ON_CVE_FINDINGS`
switches these jobs on, and they feed `required`, the only required check on
`main`. A failing audit therefore blocks every PR that runs that project's
checks, including PRs that do not touch its dependencies.

Some advisories cannot be fixed, and some are disputed as not being
vulnerabilities at all. GHSA-fc5q-39xc-vjpf (picomatch ReDoS, high) is a
textbook example: it reached npm on 2026-11-17 with no patched version, Snyk
has revoked it, and the picomatch maintainer and the Vite team dispute it.
vite, tinyglobby, fdir and @parcel/watcher all depend on the affected
picomatch 4, so there is no upgrade path. It blocked every frontend and
documentation_portal PR.

`npm audit` has no way to ignore an advisory, unlike pip-audit, pnpm and
Yarn. `--audit-level` only changes the exit code, and `--omit=dev` would stop
auditing the build tooling. That tooling runs in CI and on developer
machines, where supply-chain attacks usually land.

Dismissing the Dependabot alert does not unblock CI either. `npm audit` does
not read GHAS state, and Security reviews dismissals on a much longer
timescale than PRs need.

## Decision

Projects that need to accept an advisory run their audit gate through
[better-npm-audit](https://github.com/jeemok/better-npm-audit), which reads
reviewed, expiring exceptions from a `.nsprc` file in the project root.
Every other high or critical finding still fails the gate.

- **Same gate, fewer findings.** The "Fail on high/critical findings" step
  runs `npx --no better-npm-audit audit --level high` instead of
  `npm audit --audit-level=high`. It uses the same advisory data and the same
  threshold.
- **Pinned like any other dependency.** better-npm-audit is a dev dependency
  of each project that uses it, so its lockfile pins the whole tree and
  Dependabot updates it. `--no` stops `npx` from downloading an unpinned copy.
- **One exception per advisory, per project.** Each entry is keyed by its
  GHSA ID and carries:
  - `notes`: why it is accepted, the matching Dependabot alert, and when to
    remove it. The tool prints this in the job log, so keep it to one line.
  - `evidence`: links backing the decision. The tool ignores this field.
  - `expiry`: an ISO date. Once it passes, the gate fails again and the entry
    must be reviewed.
- **Only where needed.** Projects without exceptions, such as the two
  system_tests projects, keep plain `npm audit`.
- **Dependency review agrees.** The frontend dependency review fails a PR
  that changes a vulnerable package, so it passes the active, unexpired GHSA
  keys of [frontend/.nsprc](../../frontend/.nsprc) to `allow-ghsas`.
- **GHAS stays separate.** An exception dismisses nothing. The Dependabot
  alert stays open, and Security dismisses it through the usual in-product
  flow, or GitHub closes it if the advisory is withdrawn.

The first exception is GHSA-fc5q-39xc-vjpf in
[frontend/.nsprc](../../frontend/.nsprc) and
[documentation_portal/.nsprc](../../documentation_portal/.nsprc).

### Options considered

1. (SELECTED) better-npm-audit with per-project `.nsprc` exceptions
2. A local script filtering `npm audit --json` against a checked-in list
3. Another wrapper tool: audit-ci or osv-scanner
4. Set `HALT_ON_CVE_FINDINGS` to `false`
5. Remove the vulnerable dependency: downgrade vite, or override picomatch
6. Wait for the advisory to be withdrawn or the alert to be dismissed

#### Option 1 (SELECTED): better-npm-audit

- Adopted because: it is maintained, uses `npm audit` itself, and supports
  notes and expiry dates per exception, with no code of our own.
- Adopted despite: about 20 extra dev dependency packages per project, most of
  them for its table output, and a separate `.nsprc` per project.

#### Option 2: Local script

- Rejected because: it is more code and data to own than a maintained tool.
- Rejected despite: it needs no extra dependencies, and one list could serve
  every project.

#### Option 3: audit-ci or osv-scanner

- Rejected because: audit-ci has had no release since mid-2024. osv-scanner
  has no severity threshold, so it would also fail on moderate and low
  findings.
- Rejected despite: osv-scanner is actively maintained and needs no npm
  packages.

#### Option 4: Switch the gate off

- Rejected because: it turns off every audit gate in the repository, not just
  this finding.
- Rejected despite: it needs no change at all.

#### Option 5: Remove the vulnerable dependency

- Rejected because: when no fix exists, this means a downgrade or a fork.
  For picomatch, only vite below 6.3 avoids picomatch 4, a large regression,
  and a fork is a worse supply-chain risk than the advisory.
- Rejected despite: it clears the finding for real, and remains the first
  thing to check before adding an exception.

#### Option 6: Wait

- Rejected because: PRs stay blocked for as long as GitHub or Security take,
  which can be weeks.
- Rejected despite: it leaves the tooling unchanged.

## Consequences

- PRs are no longer blocked by an advisory that has been reviewed and
  accepted. Every other high or critical finding still blocks them.
- Accepting an advisory is a reviewed code change. The `.nsprc` entry is
  visible in the PR diff, and its reason and expiry are printed in every
  audit run.
- An entry must be removed once its condition is met, for example when the
  advisory is withdrawn or downgraded below high. Until then the expiry date
  forces a review. Unused exceptions are reported in the job log but do not
  fail it.
- An advisory found in two projects needs an entry in each project's
  `.nsprc`.
- better-npm-audit and its dependencies appear in each project's SBOM.

## Supporting material

- [GHSA-fc5q-39xc-vjpf](https://github.com/advisories/GHSA-fc5q-39xc-vjpf)
- [Snyk revocation](https://security.snyk.io/vuln/SNYK-JS-PICOMATCH-21248802)
- [picomatch maintainer's position](https://github.com/micromatch/picomatch/pull/235#issuecomment-6315749381)
- [Vite issue closed as a false positive](https://github.com/vitejs/vite/issues/24131)
- Advisory-database corrections: [withdraw (#11395)](https://github.com/github/advisory-database/pull/11395), [downgrade (#11397)](https://github.com/github/advisory-database/pull/11397)
