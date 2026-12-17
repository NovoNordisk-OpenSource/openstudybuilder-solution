# Import a new CDISC CT package

CDISC publishes its controlled terminology (CT) every quarter. This guide describes how to bring a new
release into OpenStudyBuilder (OSB): upload the files of each catalogue, let OSB detect where they disagree,
review the changes and their impact on your sponsor terminology and study data, settle what is open, and import.

Nothing is written to the OSB library until the very last step. Everything before it happens in a
separate **staging** area, so you can stop, re-upload and start over without any risk to the existing data.

## Before you start

- You need the **Library.Import** role and the "Standards Import" feature flag must be **enabled**.
  The menu entry (*Library > Import*) is hidden otherwise.
- The final import must be **enabled** by an administrator in *Administration > Standards Import Configuration*
  (see [Administration](#administration)). It is disabled by default. Everything else works either way.
- Have the files of the release at hand (all sharing the same *effective date*, e.g. `2026-03-27`):
    - one CDISC package file (JSON) per catalogue: SDTM CT, SEND CT, ADaM CT, CDASH CT, ...
    - the *paired view* workbooks (`.xlsx`) published alongside the release (SDTM, SEND, ADaM)
    - optionally, the *terminology changes* spreadsheets (`.xls`), one per catalogue

::: details Let OSB find new releases for you
**Fetch new releases from CDISC** on the releases list looks up what CDISC has published since the last known
release and stages its **mandatory catalogues** (SDTM CT and ADaM CT by default, see [Administration](#administration)).
You are asked for your own CDISC Library API key, which is used for that request only and never stored.
Other catalogues must still be uploaded manually.
:::

![Standards Import landing page listing the releases](/images/cdisc/import_new_ct_package/00_releases_list.png "List of releases with their status.")

The releases list shows, for each release, the catalogues uploaded, the pairing and changelog workbooks
received per catalogue, the number of open issues, and a **Ready for import** indicator
(analysed, fully assessed, nothing left open).

## The process at a glance

```mermaid
flowchart LR
    A["1. Upload files"] --> B["2. Analysis<br/>+ sponsor impact<br/>(automatic)"]
    B --> C["3. Review"]
    C --> D{"Open findings?"}
    D -->|yes| E["4. Settle findings"]
    E -->|re-analyse| B
    D -->|no| F["5. Import"]
    F --> G["6. Verify"]
```

The chip next to the release title tells where you are: *1. Review*, *2. CDISC Analysis*,
*3. Sponsor Impact Assessment*, *4. Importing*, *5. The End*.

Two kinds of findings can come up:

| | Raised by | Examples |
|---|---|---|
| **CDISC conflicts** | The analysis | Catalogues disagree on a definition; stray quotes; a name codelist that cannot be paired; a sponsor name to choose for a new term |
| **Sponsor impact findings** | The assessment | A new CDISC term collides with a sponsor term; a CDISC change hits a term already used in OSB |

Each finding is either **Open** (blocks the import until settled) or **Informational** (advisory; acknowledge it
to close it).

## 1. Upload the files

Open *Library > Import* and click **Start new release**. The release page shows one card per catalogue.
The mandatory catalogues are always shown (placeholder if not uploaded yet), others appear as you upload them.

![Release page with one card per catalogue](/images/cdisc/import_new_ct_package/01_release_page.png "One card per catalogue, with its files, open issues and review progress.")

- **Upload package** on a card, or **Add a catalogue** for any other one. OSB reads the catalogue and the
  effective date from the file itself, so there is nothing to choose. Files of another release are flagged.
- **Pairing workbook** (recommended, SDTM/SEND/ADaM): tells OSB which name codelist goes with which code
  codelist. Without it, new codelists are not paired.
- **Changelog** (optional): CDISC's own explanation of what changed. It is shown next to the differences
  during review and has no effect on the import.
- **Replace package** swaps the file. Identical content changes nothing; a changed file sends the
  release back for a new analysis. Decisions already taken are kept.
- Every mandatory catalogue must be present before the analysis can start.
- **Review** on a card (before the analysis) compares the new package with the previous release of that
  catalogue.

::: warning
Once a release is imported, no file can be uploaded for it anymore. This why some we block the process until mandatory catalogues are uploaded.
:::

## 2. Analysis and sponsor impact assessment

Both run **by themselves**, in the background, as soon as every mandatory catalogue is in. The page can be
left meanwhile; it picks up where it stands when you come back (jobs are also listed in the *Background jobs*
dialog, *Standards import* tab).

1. **Analysis** groups all catalogues and looks for disagreements. Most are settled automatically with the
   catalogue priority order and the [saved rules](#resolution-rules). It also pairs name/code codelists and
   builds the sponsor preferred names. Whatever remains is raised as an **open** CDISC conflict.
2. **Sponsor impact assessment** follows right after, **even if CDISC conflicts are still open**. It compares
   the release with your sponsor codelists and terms and with everything in OSB that refers to a CDISC term.

::: tip Partial assessment
A sponsor term can only be compared once the name of the CDISC term is known. Concepts that still have an
open (or decided but not yet applied) CDISC conflict are therefore **left out** of the assessment, and the
rest is assessed. The release page tells how many concepts were skipped; they are assessed by the next
analysis, once their conflicts are settled. A partially assessed release cannot be imported.
:::

Each catalogue card then shows its **open** and **informational** counts (or *No conflicts*) and, once the
assessment is done, a *Codelists reviewed* progress bar.

![Analysis in progress banner](/images/cdisc/import_new_ct_package/02_analysis_in_progress.png "Banner shown while the analysis and assessment run.")

If the assessment fails or did not start, a banner offers **Retry assessment**. A failed analysis puts the
release back to the upload stage.

## 3. Review the release

Click **Review** on a catalogue card (or **Fix open issues** to land directly on what blocks the import).
The review is organized by catalogue: use the *Catalogue* filter to work through one at a time.

![Review dialog listing the codelists](/images/cdisc/import_new_ct_package/03_review_codelists.png "Codelists table with the filter bar.")

Switch between **Codelists** and **Terms**, and narrow the list with the filters:

| Filter | Use it to |
|---|---|
| Catalogue | Work through one catalogue |
| Changed attributes | New / Changed / Unchanged / Removed |
| Membership changes | Terms added to or removed from codelists (and the reverse for terms) |
| Status > *Only open issues* | List what blocks the import (on by default when opened from **Fix open issues**) |
| Sponsor terms > *Has sponsor terms* (codelists only) | List codelists extended with sponsor-defined terms, where collisions can occur |
| Review state | *Not reviewed* or all |

What good looks like for a regular quarterly release: a few dozen new codelists, a few hundred new terms, a
modest number of changed ones, and **unchanged dominating** by far.

::: danger STOP if thousands of codelists or terms show as changed
It means the staged values do not match how the existing data was written. Nothing has been written yet, so no
harm is done; report it instead of importing.
:::

Click a row to open it:

- **Codelist**: attribute comparison with the previous release, findings, and its terms (filter on *only changed* /
  *only findings*). Once its findings are settled, **Mark as reviewed**. This is a progress aid (it feeds the
  card's progress bar) and never blocks the import.
- **Term**: findings, codelist membership (added / removed / stays), and:
    - **Downstream usage** – everything in OSB that refers to the term, studies first, by priority:
      **High** (live study that this release reaches), **Medium** (live study pinned to an older sponsor CT
      package, not reached until it moves to a newer one), **Low** (locked or released study); then the library.
      Each line shows what it is, how the term is used, and who last changed it.
    - **Changelog** – what was reported, decided and reviewed on this concept in this release, by whom, or by which rule.
    - **Term history** / **Codelist history** – the concept across the last releases of the catalogue.
    - A small marker flags concepts for which CDISC provides changelog information.

![Term review page](/images/cdisc/import_new_ct_package/04_term_review.png "Term page with findings, codelist membership and downstream usage.")

## 4. Settle the findings

Findings are listed (with the type, the competing values and the catalogue supplying each) in a group
**Open (blocking)** and a group **Informational** on the codelist and term pages. Use the row menu to
**Resolve** one.

![Resolve dialog](/images/cdisc/import_new_ct_package/05_resolve_dialog.png "Resolve dialog with strategy, note and 'Save as rule'.")

**Open** findings block the import until they are settled; **Informational** ones never block it, but should be
looked at and acknowledged (and must be before a codelist can be marked as reviewed).

| Finding | Typical choices |
|---|---|
| Conflicting values / term sets | Prefer a catalogue, pick or type a value, merge lists, drop a term from the codelist, ignore |
| Unwanted quotes | Strip quotes |
| Sponsor name, codelist pairing | Accept, rewrite (regex or steps), use the submission value, pick a pairing |
| Sponsor term has the exact name of a new CDISC term | **Acknowledge** (keep both), remove the sponsor term from the codelist, or retire it. The last two are refused while anything still uses it: check *Downstream usage* |
| CDISC term removed from a codelist / submission value changed, **and the term is used in OSB** | Decide knowingly; the downstream usage tells who is affected |
| Near-duplicate, overlapping codelist, sponsor name diverged (informational) | **Acknowledge** |

A free-text **note** can be added to any decision.

**Save as rule** (note required) makes the same decision automatically in the next quarterly releases.
Choose how far it reaches: this occurrence only, this concept, this property for all concepts, or everything of
this kind.

A decision can be taken back (**Undo**); the item goes back to the queue.

::: warning Decisions are applied by re-analysing
Settling a CDISC conflict only **records** the decision. A banner on the release page reminds you that
decisions are pending: click **Re-analyze** to apply them. The assessment then runs again and now
covers the concepts that had been left out. This is safe to repeat. Decisions about sponsor impact
findings take effect immediately but are refused while an assessment is running.
:::

Repeat until no open finding remains, nothing is skipped and nothing is pending.

::: tip The duplicate detection is not exhaustive
New CDISC terms are compared with the sponsor terms of the same codelist on their name and submission value:
exact matches are always caught, near matches (case, punctuation) are flagged as informational. Two terms that
mean the same thing but are written differently are only caught when the **semantic check** is enabled
on your installation, and even then it gives an opinion, not a certainty.

To dig deeper, list the codelists most likely to hold such a duplicate: in the **Codelists** table, set
*Membership changes* to **Added** and turn on **Sponsor terms > Has sponsor terms**. Open each codelist and compare
its new terms with the sponsor terms of the codelist.
:::

![Codelists with added terms and sponsor terms](/images/cdisc/import_new_ct_package/06_sponsor_duplicates_filter.png "Codelists with added terms and sponsor-defined terms.")

## 5. Import

When the release is **Ready for import** (analysed, fully assessed after the last analysis, nothing open),
it can be imported.

- OSB re-checks the sponsor and usage situation one last time right before starting and refuses if something
  changed since the assessment (for example, a study started using a term you decided to retire). Settle the
  new item and try again.
- The import runs as a background job. When it succeeds, the release is `IMPORTED`.
- If it fails, the error is on the job and the import can be retried.

<!-- TODO: the branch's release page has no import action any more (ReleaseTasks.vue, which held "Approve and import", is no longer used). Confirm where the import is triggered, then document it here and add screenshot 07_import.png -->

## 6. Verify the result

- The new package appears in the CT packages of each catalogue (*Library > CT Packages*), chained to the previous one.
- The package comparison between the previous and the new effective date lines up with what the review showed.
- An updated codelist has a new version and the previous one is closed at the release date; unchanged codelists
  have exactly one version.
- Terms dropped by CDISC are closed in their codelist, not deleted.

<!-- TODO screenshot: 08_ct_packages.png - CT packages page showing the new package -->

## Administration

*Administration > Standards Import Configuration* applies to every release:

- **Enable the final import step** – the switch that allows step 5.
- **Mandatory catalogues** – must all be uploaded before the analysis starts.
- **Expected workbooks** – catalogues expected to come with a paired view workbook (informational only).
- **Resolution rules** – the saved decisions that analysis applies without asking.

### Resolution rules

![Resolution rules table](/images/cdisc/import_new_ct_package/09_resolution_rules.png "Resolution rules table with its filters.")

The table lists every rule (what it applies to, the action, priority, how many times and when it was last
applied, who created or edited it) and can be filtered by finding type, action, scope and state
(enabled, disabled, never applied). The narrowest rules are tried first; between rules of the same reach,
the lowest priority number wins, and the first rule that fits settles the finding.

Each rule can be **enabled/disabled**, **edited** (value, pattern, rewrite steps, catalogue, priority, note)
or **deleted**. A change takes effect at the next analysis; findings already settled keep their decisions.

## Good to know

- Everything before the import can be repeated safely: re-uploading, re-analysing and re-assessing never touch OSB.
- Re-analysing makes the last assessment outdated: the assessment runs again automatically.
- A release can only be imported once, and a release older than the latest imported cannot be imported.
