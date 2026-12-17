# Study Activities

The Schedule of Activities (SoA) is the foundation of study set-up in OpenStudyBuilder. The SoA and its Activity Instances are key to the digital data flow: a single structured definition of what is done, and what is collected, is reused for the protocol, CRF specification, SDTM and ADaM.

A Study Activity is the definition of an assessment or procedure performed on a subject.

To read more about Activities and Activity Instances, see [Activity Concepts](../library/activity_concepts.html) in the Library section of the User Guide.

The SoA exists at three levels:

| View | Where | Content |
|------|-------|---------|
| Protocol SoA | Protocol section 1.3 | High-level overview for the investigator and site staff |
| Detailed SoA | Protocol section 8 and appendices | Study Activities scheduled by visit: what is performed or observed in the study; not specific to ADaM, SDTM or data collection |
| Operational SoA | Data collection specification | Activity Instances (biomedical concepts) scheduled by visit; the basis for the data collection specification and the link to SDTM and ADaM |

[![SoA levels](/images/user_guides/soa_levels.png)](/images/user_guides/soa_levels.png)

_<p style="text-align: center;">Illustration of the three SoA levels.</p>_

> [!NOTE]
> Where the feature is enabled, the Protocol view also offers a **Protocol - Lab table**, which shows laboratory parameters by visit. It is an alternative view at the protocol level, not a fourth level, and is described under [Protocol Lab Table](#protocol-lab-table). This feature is controlled by a feature flag and may not be available in every environment.

> [!NOTE]
> Protocol section numbers refer to the [ICH M11 Clinical electronic Structured Harmonised Protocol (CeSHarP) template](https://www.ema.europa.eu/en/documents/template-form/ich-m11-clinical-electronic-structured-harmonised-protocol-cesharp-template-step-5_en.pdf), Step 5, 11 December 2025 (EMA/CHMP/ICH/778801/2022). The Schedule of Activities is section 1.3 and Trial Assessments and Procedures is section 8 of that template.

Defining the SoA is done in this order:

1. Select the study activities and their grouping (**Study Activities** tab).
2. Schedule the activities by visit and choose what appears in the protocol overview (**Schedule of Activities** → **DETAILED**).
3. Add footnotes (**MANAGE FOOTNOTES** in the **PROTOCOL** or **PROTOCOL - LAB TABLE** view).
4. Preview the result (**Schedule of Activities** → **PROTOCOL**, and **Data Specifications** → **Operational SoA**, described in [Study Data Specifications](data_specifications.html)).

The conceptual walkthrough below shows the same order with example data. It is an illustration only: screens and options are simplified. The detailed, step-by-step instructions are in the Quick Guide of each section: [Study Activities](#study-activities), [Detailed SoA](#detailed-soa), [SoA Footnotes](#soa-footnotes) and [Protocol SoA](#protocol-soa).

A simulated user types, clicks and ticks through each step. Use **Play** to run all steps, **Prev** and **Next** to move at a comfortable pace, and **Reset** to start again.

<SoaPlaybook />

| Page | Menu path | Purpose |
|------|-----------|---------|
| Study Activities | **Studies** → select study → **Define Study** → **Study Activities** → **Study Activities** tab | Select which activities belong to the study |
| Detailed SoA | **Define Study** → **Study Activities** → **Schedule of Activities** tab → **DETAILED** | Schedule activities by visit and control protocol visibility |
| Protocol SoA | **Define Study** → **Study Activities** → **Schedule of Activities** tab → **PROTOCOL** | Preview the protocol overview table |
| Protocol - Lab table | **Define Study** → **Study Activities** → **Schedule of Activities** tab → **PROTOCOL - LAB TABLE** | Preview the laboratory assessments and their parameters as a protocol table, optionally with the visit structure |
| [Study Activity Instances](data_specifications.html#study-activity-instances) | **Define Study** → **Data Specifications** → **Study Activity Instances** tab | Select the Activity Instances (biomedical concepts) for each study activity, and set data supplier, origin and baseline details |
| [Operational SoA](data_specifications.html#operational-soa) | **Define Study** → **Data Specifications** → **Operational SoA** tab | Review the Activity Instances (biomedical concepts) selected for the study and the visits where they are scheduled. Activity Instances define what exactly is measured or recorded, and are the basis for data collection, SDTM and ADaM |
| [Auxiliary Devices](data_specifications.html#auxiliary-devices) | **Define Study** → **Data Specifications** → **Auxiliary Devices** tab | Record the auxiliary devices (for example glucose meters) used to collect data in the study |
| Complexity score | **Define Study** → **Study Activities** → **Schedule of Activities** tab | See the study's calculated complexity score and how visits and activities contribute to it |

> [!NOTE]
> **Protocol - Lab table** and the **Complexity score** are controlled by feature flags and may not be available in every environment.

---

## Study Activities

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Study Activities** tab.

**Purpose:** Select the activities that belong to the study. These activities are reused in data specifications, data collection specifications, data processing and data analysis.

**When to use:** At the start of SoA definition, and whenever an assessment is added to or removed from the study.

| Source | Use when | Result |
|--------|----------|--------|
| **Select from studies** | A similar study already has the activity | Activity is copied; SoA group follows the source study and can be changed later |
| **Select from library** | The activity exists in the library standards | Activity is added with the SoA group chosen in the form |
| **Create placeholder activity** | The activity does not exist in the library | A placeholder is created; see [Activity Placeholder Requests](#activity-placeholder-requests) |

Each study activity has two kinds of grouping, explained in the Quick Guide below: the **Activity group** and **Activity subgroup** from the library, which are chosen by selecting the row with the wanted grouping and can be changed later in **Edit** when the activity has more than one library grouping, and the **SoA group**, which describes the activity in this study and can be changed later.

**Prerequisites:** Study exists; library activities are approved (see the library user guide).

### Quick Guide

::::details Show Quick Guide

:::details Add activities from the library

1. Open the **Study Activities** tab. The toolbar offers the status filters (A), **Select rows** (B), **REVIEW ACTIVITY UPDATES** (C), the add (+) icon (D), filters (E), column selection (F), download (G) and history (H).
[![Study Activities tab toolbar](/images/user_guides/guide_activities_02_study_activities_tab.png)](/images/user_guides/guide_activities_02_study_activities_tab.png)
2. Select the (+) icon (D). **Add study activities** opens.
3. On **Select method**, choose **Select from library** (A) and select **CONTINUE** (B). The Source table above describes when each source fits.
[![Select method](/images/user_guides/guide_activities_04_add_select_method.png)](/images/user_guides/guide_activities_04_add_select_method.png)
4. On **Select activities**, the controls used in steps 5 to 7 are **Search** (A), which finds activities, **Show selected Activities** (B), which lists what has been picked so far, **Use the same SoA group for all** (C), the copy icon in the table header (D) and **SAVE** (E).
[![Select activities from the library](/images/user_guides/guide_activities_05_add_select_activities.png)](/images/user_guides/guide_activities_05_add_select_activities.png)
5. Select the checkbox of each wanted row and choose its **SoA group** in the row dropdown. The **SoA group** (for example *Safety* or *Efficacy*) describes the context of the activity in this study and comes from a general codelist. Alternatively, tick **Use the same SoA group for all** (C) to set one SoA group for every selected row.
6. The copy icon in the table header (D) ticks the rows that are listed at that moment, so apply **Search** (A) or the column filters first; otherwise unwanted rows are ticked as well. Rows that only load when the table is scrolled further are not ticked, so check the result with **Show selected Activities** (B) before saving.
7. Select **SAVE** (E).

:::

:::details Narrow the list with filters

The filter icon (**Select filters**) at the top right of the table opens one filter per column (**Activity group**, **Activity subgroup**, **Activity**, **Definition**, **Synonyms**, **Abbreviation** and **Data collection**). The icon next to it selects which columns are shown. In the image below, which has its own letters, the filter icon (A) shows the filter row, the **Activity subgroup** filter (B) is set to *Biochemistry* so that only rows with that subgroup are listed, and **CLEAR ALL** (C) removes all filters.

[![Activities filtered on Activity subgroup](/images/user_guides/guide_activities_05b_filter_activities.png)](/images/user_guides/guide_activities_05b_filter_activities.png)

The same activity can be listed several times, once for each **Activity group** and **Activity subgroup** it is defined under (for example *Bilirubin* under *Biochemistry*, *Hepatic Event* and *Urinalysis*). The initial grouping is chosen by selecting the row that carries the wanted group and subgroup; filtering on **Activity group** and **Activity subgroup** narrows the list to those rows. To change the grouping later, open **Edit** and select another library-defined **Activity group** or **Activity subgroup**. A selector is disabled when only the current choice is available; removing and re-adding the activity is not required.

:::

:::details Add activities from other studies

1. Follow steps 1 to 3 of **Add activities from the library** and choose **Select from studies**.
2. Select the study to copy from, then pick the activities. The SoA group is taken from the source study.
3. Select **SAVE**.

:::

:::details Change the SoA group of an activity

1. Select the three-dot menu at the start of the row (A). The menu offers **Edit**, **Exchange Activity**, **Remove Activity**, **History** and **Comments**.
[![Row actions](/images/user_guides/guide_activities_09_row_actions.png)](/images/user_guides/guide_activities_09_row_actions.png)
2. Select **Edit**. In **Edit study activity**, change **SoA group** (A). **Library**, **Activity** and **Data collection** are read-only. **Activity group** and **Activity subgroup** can be changed to another library-defined grouping; a selector is disabled when no alternative is available.
[![Edit study activity](/images/user_guides/guide_activities_10_edit_study_activity.png)](/images/user_guides/guide_activities_10_edit_study_activity.png)
3. Select **SAVE** (B).
:::

::::

### Experienced

**Do this when:**
- An activity has to be replaced by another one: use **Exchange Activity** from the row menu. The same three sources as in the add dialog are offered; pick the replacement, choose its **SoA group** and select **SAVE**. The row keeps its study activity ID, its scheduled visits and its footnote links; only the activity, its grouping and the **SoA group** chosen in the dialog change. A blue banner on the **Select activities** step shows the activity being exchanged.
- Several activities need the same change: switch on **Select rows**, tick the rows and select the batch edit icon (**Batch edit selected rows**). The dialog sets one **SoA group** for all selected rows, overwriting the existing value, or deletes the selected activities from the study.
- Library activities have been renamed, regrouped or retired since they were added: select **REVIEW ACTIVITY UPDATES**. Each change is listed with **ACCEPT** and **DECLINE**. Requested (placeholder) activity updates are not part of this list.

**Quality checks:**
- Every study activity has an **SoA group**.
- The status filter at the top (**All**, red exclamation mark, warning triangle, comment) is back on **All** after use, so that no rows appear to be missing.

**Clarifications:**
- The status filters (A) show only the rows with a given status:

  | Filter | Shows |
  |--------|-------|
  | **All** | Every study activity (default) |
  | Red exclamation mark | Activities that need a decision: a newer library version where no decision has been made yet (the row menu offers **Update activity version**), and a submitted placeholder request that the library has approved (the row menu offers **Update to approved activity**). These rows have a red mark on the row menu |
  | Warning triangle | Activities with a newer library version where the update was declined and the old version kept |
  | Comment | Activities that have comments, active or resolved |

  The status filter works together with the column filters.
- Activities already in the study cannot be added a second time.
- **Remove Activity** also removes the activity's visit scheduling and its footnote links, but not the footnotes themselves. A footnote linked to several items keeps its other links. The confirmation only reads "The study activity '…' will be removed" and does not mention the scheduling or the links.

**Implementation details:**
- **SoA group** values come from a codelist. If the dropdown is empty, the SoA group codelist is missing (see Troubleshooting).

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| Activity is missing from the library list | It is not approved, or already in the study | Library status; duplicate | Check the library status; search the study list |
| Copy icon or checkbox is disabled on a row | Row is already in the study or on the selection list | Duplicate selection | Skip the row |
| **SoA group** dropdown is empty | Codelist is not populated | Sponsor codelists not imported | Ask the administrator to import the SoA group codelist |
| Activity group or subgroup is disabled in **Edit** | No alternative is available | The activity has only one **Activity group** or **Activity subgroup** defined in the library | No action needed; the selector is enabled when the library defines another grouping for the activity |

**Undo vs not undoable:**
- Adding an activity and editing the SoA group can be reverted by removing the activity or editing again; changes are listed under **History**.
- **Exchange Activity** replaces the activity in place and keeps the study activity ID, the scheduled visits and the footnote links. To go back, exchange it again and choose the original activity and **SoA group**; the scheduling and footnote links are still there afterwards.
- **Remove Activity** drops the activity's visit scheduling and footnote links. Adding the activity again creates a new study activity with a new ID and does not restore them; the visits and footnote links have to be set again.

**Check before acting:** Before **Remove Activity**, open the Detailed SoA and note the scheduled visits and linked footnotes of the activity.

### Related topics

- [Activity Placeholder Requests](#activity-placeholder-requests)
- [Detailed SoA](#detailed-soa)
- [Study Metadata Comparison](../reports/study-metadata-comparison.html) - the **Activities** and **Collections** tabs compare the selected activities and their scheduling between two studies or two versions of a study

---

## Activity Placeholder Requests

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Study Activities** tab → (+) icon → **Create placeholder activity**.

**Purpose:** Plan the study with an activity that does not yet exist in the library. A placeholder can be used in the SoA at once. It is listed on the **Study Activities** tab with Library **Requested** and a highlighted (amber) row. The same request also appears in the library, under **Library** → **Concepts** → **Activities** → **Activities**, with Library **Requested**, so that library users can review it.

How the request is made depends on the feature flag `streamline_placeholder_activities`:
- **Enabled:** the request is made automatically when the placeholder is saved. There is no submit step.
- **Disabled:** the form starts with a **Select method** step offering **Request activity** (request and submit for approval) and **Create a placeholder activity** (create a placeholder without submitting for approval).

**When to use:** A required assessment (for example a new laboratory parameter) is missing from the library.

**Prerequisites:** No activity with the same name, activity group and activity subgroup exists in the library. The same name with a different group or subgroup is allowed: a separate placeholder is then created, and it is not added as an extra grouping of the existing library activity.

### Quick Guide

::::details Show Quick Guide

:::details Create a placeholder

1. Select the (+) icon on the **Study Activities** tab.
2. On **Select method**, choose **Create placeholder activity** and select **CONTINUE**.
3. Where the feature flag is disabled, the form first asks how to proceed: choose **Request activity** (A) to submit the request for approval at once, or **Create a placeholder activity** (B) to keep it as a placeholder that is not submitted. With the flag enabled this step does not appear.

   [![Select method with the two options](/images/user_guides/guide_activities_06_placeholder_type.png)](/images/user_guides/guide_activities_06_placeholder_type.png)

4. Fill in the form:
   - **Activity group** (A) and **Activity subgroup** (B) - choose the most meaningful grouping.
   - **Activity name** (C) - a specific name; vague names are hard to review.
   - **Select SoA group** (D).
   - **Description** (E) - why the activity is needed, what it measures and how it relates to the study objectives.
   - **Data collection** (F) - tick if data is collected for the activity.
5. Select **SAVE** (G). The message "Study activity added" appears and the placeholder is listed with Library **Requested**.
6. If the library already has an activity with the same name, activity group and activity subgroup, no placeholder is created. A dialog names the existing activity with its group and subgroup and asks "Do you want to reuse it?". Select **REUSE** (I) to add the existing library activity to the study, or **CANCEL** (H) to go back to the form and change the name or the grouping.

   [![Reuse dialog for an existing activity](/images/user_guides/guide_activities_59_placeholder_reuse_dialog.png)](/images/user_guides/guide_activities_59_placeholder_reuse_dialog.png)

   [![Placeholder form](/images/user_guides/guide_activities_07_placeholder_form.png)](/images/user_guides/guide_activities_07_placeholder_form.png)

:::

:::details Edit, replace or remove a placeholder

1. Find the placeholder on the **Study Activities** tab (search or filter).
2. Select the three-dot menu at the start of the row (A). The menu offers **Edit** (B), **Exchange Activity** (C), **Remove Activity** (D), **History** and **Comments**.

[![Row menu of a placeholder with Edit, Exchange Activity and Remove Activity](/images/user_guides/guide_activities_33_placeholder_row_menu.png)](/images/user_guides/guide_activities_33_placeholder_row_menu.png)

3. For an **unsubmitted** placeholder, select **Edit** to change **SoA group** (E), **Activity group** (F), **Activity subgroup** (G), **Activity name** (H), **Rationale for activity request** (I; labelled **Description** and optional when `streamline_placeholder_activities` is enabled) and **Data collection** (J). When `streamline_placeholder_activities` is disabled, the **Submit request** switch (K) sends the request to the library for approval; with the flag enabled, this switch is not shown. Select **SAVE** (L) to keep the changes. Submitted requests use the standard edit dialog: the activity name and Data collection are read-only, and there is no rationale field or submit switch.

[![Edit study activity dialog for a placeholder](/images/user_guides/guide_activities_34_placeholder_edit_dialog.png)](/images/user_guides/guide_activities_34_placeholder_edit_dialog.png)

4. Select **Exchange Activity** to replace the placeholder with a library activity once it exists. The first step, **Select method**, is preset to *Select from library*; select **CONTINUE**. In the second step, **Select activities**, search for the activity (M), tick it (O) and choose its **SoA group** (P). To give several selected activities the same SoA group, tick **Use the same SoA group for all** (N). Select **SAVE** (Q); the row becomes a library activity.

[![Exchange Study Activity: selecting the library activity and its SoA group](/images/user_guides/guide_activities_35_placeholder_exchange.png)](/images/user_guides/guide_activities_35_placeholder_exchange.png)

5. Select **Remove Activity** (D) to delete the placeholder, and confirm.

:::

:::details Check the outcome of a submitted request

1. Find the submitted placeholder: open the filters with the filter icon and set the **Library** filter to *Requested*. Select the red exclamation mark filter (A) above the table to list only the requests that need attention. A red exclamation mark (B) at the start of the row means the library has handled the request. The red mark and the red filter are also used for library activities with a newer version, so combine the red filter with **Library** = *Requested* to see requests only.
2. Open the three-dot menu.
3. If approved, select **Update to approved activity** (C). The row is replaced by the approved activity, which can differ from what was requested.

   [![Approved request with Update to approved activity](/images/user_guides/guide_activities_08_approved_request.png)](/images/user_guides/guide_activities_08_approved_request.png)

4. If rejected, select **Remove not-approved activity and get further information**. A dialog shows the activity name, the reason for rejection and whom to contact.

:::

::::

### Experienced

**Do this when:** The activity is needed in the SoA now but the library definition will take time.

**Quality checks:**
- The name is specific. If the library already has an activity with the same name, group and subgroup, the form offers to reuse that activity instead of creating a placeholder; the same name with a different group or subgroup is allowed and creates a separate placeholder.
- The description is filled in, so that the library users can review the need.

**Clarifications:**
- A placeholder that has not been submitted is highlighted in amber, both on the **Study Activities** tab and in the Detailed SoA, and shows Library **Requested** on the tab. A request that has been submitted for approval is highlighted in yellow in the Detailed SoA only. On the **Study Activities** tab, a submitted request has a plain background and shows Library **Requested**, and a red exclamation mark once the library has handled it.
- Creating a placeholder also adds the request to the library **Activities** list (**Library** → **Concepts** → **Activities** → **Activities**), where it shows Library **Requested** together with the chosen activity group and subgroup. Search for the activity name to find it. This is where the library users review the request.
- Once the library has approved a submitted request, the row gets a red exclamation mark and the row menu offers **Update to approved activity**. The red exclamation mark filter above the table lists these rows, but also library activities with a newer version; set the **Library** filter to *Requested* as well to see requests only.
- The approved activity can differ from the request, so recheck the scheduling after updating.
- The check for an existing activity compares the name (not case-sensitive) together with the activity group and subgroup chosen in the form. If no group is chosen, the name alone is compared.

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| A dialog asks "Do you want to reuse it?" when saving a placeholder | The library already has an activity with the same name, group and subgroup | The requested activity exists | Select **REUSE** to add the library activity, or **CANCEL** and change the name, group or subgroup |
| Red exclamation mark on a row | The library has handled the request, or a newer library version of the activity exists | Request approved or rejected; activity updated in the library | Open the row menu and follow the offered action. For a placeholder, **Library** shows *Requested* |

**Undo vs not undoable:**
- A placeholder can be edited, exchanged for a library activity or removed. Removing it deletes the study activity.

**Check before acting:** Before **Remove Activity**, note the scheduled visits of the placeholder in the Detailed SoA. **Exchange Activity** keeps them.

### Related topics

- [Study Activities](#study-activities)
- Library user guide: requested activities

---

## SoA Settings

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **SoA Settings** <span style="display:inline-flex; vertical-align:middle;"><MdiIcon icon="mdiCogOutline" :size="22"/></span> icon at the top right of the page.

**Purpose:** Controls the time display of the SoA header row.

**When to use:** Once per study, before reviewing or exporting any SoA view, and whenever the protocol changes its time convention. Choose **Week** if the protocol states times in weeks, and set the baseline convention to match the protocol.

**Prerequisites:** Study visits are defined (see [Study Structure - Study Visits](guide_visits.html)).

### Quick Guide

:::details Show Quick Guide

1. Select the **SoA Settings** <span style="display:inline-flex; vertical-align:middle;"><MdiIcon icon="mdiCogOutline" :size="22"/></span> icon at the top right of the **Study Activities** page.
2. In **SoA Settings**, select the **Time unit** (**Day** or **Week**) (A). Header times are shown in days or in weeks accordingly.
3. Switch **Baseline shown as time 0** on or off (B). With the switch on, the study visit duration time is used. With the switch off, the study visit day/week count is used, so baseline is time 1.
[![SoA Settings form](/images/user_guides/guide_activities_11_soa_settings.png)](/images/user_guides/guide_activities_11_soa_settings.png)
4. Select **SAVE**.

***SAVE** closes the form and keeps the setting; it can be changed and saved again at any time.*

:::

### Experienced

**Do this when:** The protocol states times in weeks rather than days, or baseline is defined as day 1 instead of day 0.

**Clarifications:**
- The setting applies to the Detailed, Protocol and Operational SoA, as stated in the form itself.

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| Header times look shifted by one | Baseline convention differs from the protocol | **Baseline shown as time 0** is in the wrong position | Switch it, save, and recheck the header row |

**Undo vs not undoable:** The setting can be changed again at any time; no study data is altered.

### Related topics

- [Detailed SoA](#detailed-soa)
- [Protocol SoA](#protocol-soa)

---

## Detailed SoA

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Schedule of Activities** tab → **DETAILED**.

**Purpose:** Schedule activities by visit and choose what appears in the protocol SoA. Footnotes are managed in the protocol views; see [SoA Footnotes](#soa-footnotes).

**When to use:** After the study activities and the study visits have been defined.

**Prerequisites:** Study activities and study visits exist.

### Quick Guide

::::details Show Quick Guide

:::details Orient on the page

1. Choose **DETAILED** (A) or **PROTOCOL**.
2. The table has four levels: SoA group, Activity group, Activity subgroup and Activity. Use **Expand table** (B) to open all levels at once, or the chevron at the start of a row to open one level.
3. The toolbar icons are **Bulk actions** (C, folder icon), download (D) and history (E).
4. Each row ends with the eye icon **Include in protocol SoA** (F) and the three-dot row menu (G).
[![Detailed SoA](/images/user_guides/guide_activities_12_detailed_soa.png)](/images/user_guides/guide_activities_12_detailed_soa.png)
5. The **Complexity score** next to the toolbar is shown only where the feature is enabled (see [Complexity Score](#complexity-score)).
:::

:::details Schedule an activity

1. Open the SoA group, the activity group and the activity subgroup that contain the activity, using the chevron at the start of each row.
2. Find the visit column by its short name in the header (A) and the activity by its name (B).
3. Tick the checkbox where the activity row meets the visit column (C) to schedule the activity at that visit. Clear it to unschedule. A ticked checkbox (D) means the activity is scheduled at that visit.
4. The change is saved at once and the **Complexity score** is recalculated (see [Complexity Score](#complexity-score)); there is no SAVE button.
[![Schedule an activity at a visit](/images/user_guides/guide_activities_20_schedule_cells.png)](/images/user_guides/guide_activities_20_schedule_cells.png)

> [!NOTE]
> The small checkboxes next to the visit names in the header do not schedule anything. They select visits to be grouped into one collapsible column, see the next section.
:::

:::details Group visits into one column

Visits that are scheduled in the same way can be shown as a single, collapsible column in the Detailed SoA.

1. Tick the small checkbox next to the visit name in the header for each visit to group (B, C). At least two visits are needed: the **Group selected visits together** icon (A) appears in the toolbar only when two or more visits are ticked.
[![Select the visits to group](/images/user_guides/guide_activities_24_select_visits_to_group.png)](/images/user_guides/guide_activities_24_select_visits_to_group.png)
2. Select the **Group selected visits together** icon (A). A dialog lists the selected visits (D).
3. Choose how the grouped column is labelled (E):
   - **Range** (for example V1-V2) is available only when the ticked visits are consecutive. If they are not, the option is disabled and a message explains that only consecutive visits can be grouped in a range.
   - **List** (for example V1, V3) names every visit in the group.
4. Read the notes in the dialog. If the footnotes of the selected visits differ, a warning states that the visit group shows all the footnotes, so it must stay clear to which visit each footnote applies.
[![Group selected visits together dialog](/images/user_guides/guide_activities_25_group_visits_dialog.png)](/images/user_guides/guide_activities_25_group_visits_dialog.png)
5. Select SAVE (F). If the activities scheduled at the selected visits differ, a second dialog, **Add collapsible visit group**, opens. The warning (G) states that the group could not be created automatically.
6. Open **Select a template** (H) and choose one of the selected visits. That visit acts as the template: the activities scheduled at it overwrite those of the other selected visits.
[![Add collapsible visit group dialog with the template list open](/images/user_guides/guide_activities_26_template_dialog_open.png)](/images/user_guides/guide_activities_26_template_dialog_open.png)
7. With a template chosen (here V1, I), select SAVE (J).
[![Add collapsible visit group dialog with a template chosen](/images/user_guides/guide_activities_27_template_dialog_selected.png)](/images/user_guides/guide_activities_27_template_dialog_selected.png)
8. The visits now appear as one column in the header, named by the format chosen, for example V1-V2 (K).
[![Visits V1 and V2 grouped into one column](/images/user_guides/guide_activities_28_visit_group_created.png)](/images/user_guides/guide_activities_28_visit_group_created.png)
9. To undo the grouping, select the bin icon **Delete this group** (L) in the header of the grouped column, and confirm that the visit group is un-collapsed.
10. The grouping is also shown under **Define Study** → **Study Structure** → **Study Visits**. In **TABLE VIEW**, the **Collapsible visit group** column (M) holds the group name, for example V1-V2, on every visit row of the group (N). See [Study Visits](guide_visits.html) for the other visit functions.
[![Collapsible visit group column in Study Visits](/images/user_guides/guide_activities_29_study_visits_table.png)](/images/user_guides/guide_activities_29_study_visits_table.png)

> [!IMPORTANT]
> Choosing a template overwrites the activities scheduled at the other visits in the group. Select the visit whose schedule is the one to keep.
>
> Deleting the group later does not restore the overwritten schedules. The visits become separate columns again, but each keeps the activities copied from the template, so any other schedule must be set again by hand.
:::

:::details Show or hide a row in the protocol SoA

1. Select the eye icon at the end of a row label. The icon is on every level: SoA group, activity group (A), activity subgroup and activity (B). Hover over it to see the tooltip, for example **Show/hide Activity in the protocol SoA**.
2. Green means the row is shown in the protocol SoA; crossed-out (C) means it is hidden.
3. Each eye icon controls its own row independently: hiding a group does not hide visible child activities. When an activity row is hidden, its scheduling marks are shown on the nearest visible activity subgroup, activity group or SoA group row; if none is visible, those marks are omitted from the Protocol SoA.
[![Eye icons in the Detailed SoA](/images/user_guides/guide_activities_21_eye_icon.png)](/images/user_guides/guide_activities_21_eye_icon.png)
:::

:::details Schedule several activities at once

1. Tick the selection checkbox at the start of each wanted activity row. To select all the activities of a subgroup at once, tick the select-all icon next to the subgroup name (A); the activity checkboxes are then ticked (B).
[![Select all activities of a subgroup](/images/user_guides/guide_activities_30_select_subgroup_activities.png)](/images/user_guides/guide_activities_30_select_subgroup_activities.png)
2. With the activities selected (F), open **Bulk actions** (C) and choose **Bulk Edit Activities** (D).
[![Bulk actions menu](/images/user_guides/guide_activities_22_bulk_actions.png)](/images/user_guides/guide_activities_22_bulk_actions.png)
3. In **Batch edit study activities**, check the selected activities (G); the red cross removes one from the selection.
[![Batch edit study activities dialog](/images/user_guides/guide_activities_23_batch_edit_dialog.png)](/images/user_guides/guide_activities_23_batch_edit_dialog.png)
4. Choose the visits in **Visits** (I). **Visits** is mandatory. Choose an **SoA group** (H) only to move the activities; if none is chosen, their SoA groups stay unchanged.
5. Read the warning: the visits chosen here replace the entire existing schedule of every selected activity. The list of visits starts empty, so to add a visit, choose the visits already scheduled as well as the new one (scenario 1 in the illustration below). Choosing only the new visit removes the existing ticks (scenario 2). Activities with different schedules should not be edited together: every selected activity gets the chosen visits, so the differences between them are lost (scenario 3).
[![Batch edit: choosing the existing visits plus the new one, or only the new one](/images/user_guides/guide_activities_31_batch_edit_visits_scenarios.png)](/images/user_guides/guide_activities_31_batch_edit_visits_scenarios.png)
6. Select SAVE (J).
:::

:::details Remove several activities at once

1. Tick the selection checkboxes of the activities to remove.
2. Open **Bulk actions** and choose **Bulk Remove Activities** (C and E in the Bulk actions image of the previous procedure).
3. Confirm the question about removing the activities from the study.
:::

:::details Reorder rows

1. Select the three-dot row menu (G) at the start of the row to move, and choose **Reorder**. An arrow icon (A) appears at the left of the rows that can be moved. In the example, **Reorder** was chosen on an activity, so the activities of the same subgroup can be moved.
2. Drag the arrow icon to the new position.
3. Select **Finish reordering** at the bottom of the page to leave the reordering mode. The changes are already saved when the rows are dropped.
[![Reordering mode in the Detailed SoA](/images/user_guides/guide_activities_32_reorder_mode.png)](/images/user_guides/guide_activities_32_reorder_mode.png)

> [!NOTE]
> Reordering works only within the same context. **Reorder** on an SoA group moves only SoA groups; **Reorder** on an activity moves only the activities within the same group.
>
> The row menu has more entries. **Exchange Activity** and **Remove Activity** work as on the **Study Activities** tab, see [Study Activities](#study-activities); **Bulk Edit Activities** and **Bulk Remove Activities** are described above and appear when more than one activity is selected.
:::

::::

### Experienced

**Do this when:**
- Many activities share a schedule: use **Bulk actions**.
- A section is long: filter with **Search** and use **Expand table**.

**Quality checks:**
- Every activity expected in the protocol has its eye icon set to shown.
- Where the complexity score is enabled, the score shown above the table is plausible for the design (see [Complexity Score](#complexity-score) for what it expresses).

**Clarifications:**
- The **Instructions** functionality is not in use yet.
- The page can be downloaded with the download icon (D). The menu offers three formats: EXCEL, CSV and DOCX.

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| Activity missing from the Protocol SoA | The activity row is hidden | Eye icon crossed out on the activity row | Switch the eye icon to shown. Hiding the group does not hide the activity |
| Scheduling lost after bulk edit | Bulk edit overwrote it | Activities with different schedules were edited together | Re-schedule; edit such activities separately |
| Header times look wrong | Time unit or baseline setting | **SoA Settings** | See [SoA Settings](#soa-settings) |

**Undo vs not undoable:**
- Checkbox scheduling and eye icons can be toggled again.
- Bulk edit overwrites existing choices and cannot be reverted in one step; **History** shows the earlier state.

**Check before acting:** Before a bulk edit, confirm that all selected rows are meant to have the same schedule.

### Related topics

- [SoA Footnotes](#soa-footnotes)
- [Protocol SoA](#protocol-soa)

---

## SoA Footnotes

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Schedule of Activities** tab → **PROTOCOL** or **PROTOCOL - LAB TABLE** → **MANAGE FOOTNOTES**.

**Purpose:** Manage footnote text and link it to cells of the protocol SoA.

**When to use:** After scheduling, when a protocol statement qualifies a part of the SoA.

**Prerequisites:** The Detailed SoA exists and the activities are scheduled.

### Quick Guide

::::details Show Quick Guide

> [!IMPORTANT]
> Footnote letters follow the table order and change when activities or visits are reordered or footnotes are linked. Do not refer to a footnote by its letter in the footnote text.

:::details Review the footnotes

1. Open **PROTOCOL** or **PROTOCOL - LAB TABLE** and select **MANAGE FOOTNOTES**. The **Manage footnotes** panel opens. Footnotes are lettered automatically (a, b, c, ...) in table order, from top left to bottom right.
2. The panel offers **CREATE FOOTNOTE** (A), a chevron (B) per footnote, **Link footnote** (C), **Edit footnote** (D), **Remove footnote** (E) and a close icon (F). Hover over an icon to show its name. Creating a footnote is described in **Create a footnote** and linking in **Link an existing footnote to more cells**; the steps below cover reviewing, unlinking, editing and removing.
[![Manage footnotes panel](/images/user_guides/guide_activities_13_soa_footnotes.png)](/images/user_guides/guide_activities_13_soa_footnotes.png)
3. Select the chevron (B) of a footnote to see the SoA elements it is linked to. Each linked element is a chip (G), for example the visit **V0**. A footnote without links says *Not linked to any element yet.* and carries a red warning icon.
[![Footnote expanded to show its linked element](/images/user_guides/guide_activities_40_footnote_review_linked.png)](/images/user_guides/guide_activities_40_footnote_review_linked.png)
4. To remove a link, select the x on the chip (G). The link is removed at once and no **SAVE** is needed. Alternatively, select **Link footnote** (C) and click the linked cell in the table, as described in **Link an existing footnote to more cells**.
5. To change the text of a footnote, select **Edit footnote** (D). The **Edit footnote** view opens with a back arrow (H), a formatting toolbar (I) and the footnote text (J). Change the text and select **SAVE** (L); **SAVE** stays inactive until the text has changed. Select **CANCEL** (K) to discard the change.
[![Edit footnote panel](/images/user_guides/guide_activities_41_footnote_edit.png)](/images/user_guides/guide_activities_41_footnote_edit.png)
6. To delete a footnote from the study, select **Remove footnote** (E) and confirm with **REMOVE FOOTNOTE**. **KEEP FOOTNOTE** closes the confirmation without removing it.
7. Select the close icon (F) to close the panel.

:::

:::details Create a footnote

1. Select **CREATE FOOTNOTE** (A in the **Manage footnotes** image of **Review the footnotes**). In the first image below, which has its own letters, a hint (A) explains how to select cells; use the back arrow (B) to return to the list.
2. Choose how to create the footnote:
   - **Select from library** (C) - use a standard footnote text from the library.
   - **Select from another study** (D) - copy a footnote from another study.
   - **Create from scratch** (E) - write the text.
[![Create footnote options](/images/user_guides/guide_activities_14_footnote_mode.png)](/images/user_guides/guide_activities_14_footnote_mode.png)
3. **Select from library:** use the back arrow (F) to return to the options. The switch **Select from pre-instances** (G) chooses what is listed. It is on by default and lists footnotes with their parameter values filled in (values are shown in green); a footnote that the study already has is ticked, greyed out and marked *Already added*. With the switch off, as in the image, the list shows the templates with the parameter name in green, for example **Activity**. Use **Search** (H) to narrow the list, tick the footnote (I) and select **ADD** (J). **ADD** stays inactive until a footnote is ticked. A template with parameters has to be edited after it is added, as described in step 7.
[![Select from library](/images/user_guides/guide_activities_36_footnote_from_library.png)](/images/user_guides/guide_activities_36_footnote_from_library.png)
4. **Select from another study:** choose the study in **Study ID / Acronym** (K). Until a study is chosen the panel says *Select a study to see its footnotes.*
[![Select from another study](/images/user_guides/guide_activities_37_footnote_from_study.png)](/images/user_guides/guide_activities_37_footnote_from_study.png)
5. **Create from scratch:** write the text in the text area (M). The toolbar (L) offers bold, italic, underline, subscript, superscript, a numbered list and a bullet list. Type `[` to open the list of parameters (for example **Activity**, **ActivityGroup** and **ActivityInstance**) and pick one to insert. If parameters are inserted, select their values in the selectors below the text area before adding the footnote. **ADD** stays inactive until text has been entered and every parameter is filled.
[![Create from scratch](/images/user_guides/guide_activities_38_footnote_from_scratch.png)](/images/user_guides/guide_activities_38_footnote_from_scratch.png)
6. Optionally click one or more cells of the table to select where the footnote applies. Click a selected cell again to deselect it. The panel shows the number of selected cells. Select **ADD**. The footnote is added at the end of the list; a footnote added without selected cells shows *Not linked to any element yet.* until it is linked.
7. **A footnote selected from the library as a template must be edited.** A template has parameters, for example **Activity**, that have no value yet. After **ADD**, the footnote appears at the end of the list with a red warning icon (N). Hover over the icon to read *This footnote is a template with parameters that have not been selected yet.* Select **Edit footnote** (O).
[![Template footnote with a warning icon](/images/user_guides/guide_activities_42_footnote_template_warning.png)](/images/user_guides/guide_activities_42_footnote_template_warning.png)
8. In the **Edit footnote** view, the template text is followed by a preview (P) in which each parameter is highlighted in orange. Below the preview, each parameter has a dropdown (Q), here two **Activity** dropdowns because the text contains **[Activity]** twice. Select a value in each dropdown and select **SAVE** (R). The footnote is complete when every parameter has a value. Any links selected in step 6 are retained. If no cells were selected, link the footnote as described in **Link an existing footnote to more cells**.
[![Edit a template footnote: select the parameters](/images/user_guides/guide_activities_43_footnote_template_parameters.png)](/images/user_guides/guide_activities_43_footnote_template_parameters.png)

:::

:::details Link an existing footnote to more cells

1. In the **Manage footnotes** list, hover over the link icon of the footnote. The green button expands to **Link footnote** (A). Select it.
[![Link footnote button](/images/user_guides/guide_activities_39_footnote_link_button.png)](/images/user_guides/guide_activities_39_footnote_link_button.png)
2. Click every cell where the footnote is to appear. A cell is linked as soon as it is clicked; no **SAVE** is needed. Click a cell that is already linked to remove the footnote from it. In the image below, which continues the letters, the back arrow (B) returns to the list and the hint (C) says the same.
[![Link footnote](/images/user_guides/guide_activities_19_footnote_linking.png)](/images/user_guides/guide_activities_19_footnote_linking.png)
3. Select the back arrow (B). The list shows the new link under the chevron of the footnote. Linking can change the letters, because they follow the table order.

:::
::::

### Experienced

**Do this when:**
- A statement applies to one visit or activity only: link it to that cell.
- The same wording is used across studies: take it from the library or from another study instead of writing it again.

**Quality checks:**
- Every footnote shows at least one linked element in the list.
- A footnote text based on a template shows all its parameters; otherwise the panel says the parameters have not been selected yet.

**Clarifications:**
- The same panel is available in **PROTOCOL** and **PROTOCOL - LAB TABLE**. A footnote belongs to the layout in which it was created.
- Footnotes can also be managed from a cell. In an editable study, click a cell of the table to open a small panel with the footnotes linked to that cell; remove one with the x on its chip, add an existing footnote, or create a new footnote for that cell. Footnotes cannot be changed while the study is locked.
- Where the library or the selected study has no footnotes, the list says so.

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| Footnote says *Not linked to any element yet.* | Not attached to any cell | Linking was not completed | Select **Link footnote** and click the cells |
| A library footnote shows *Already added* | The study already has it | It was added earlier | Link the existing footnote instead |
| Letters differ from the previous export | Order in the table changed | Activities or visits reordered | Re-export |

**Undo vs not undoable:**
- Linking can be redone, and a linked cell can be clicked again to unlink it. Removing a footnote is not reversible from the panel.

**Check before acting:** Before **Remove footnote**, open the chevron to see which elements will lose the footnote.

### Related topics

- [Detailed SoA](#detailed-soa)
- [Protocol SoA](#protocol-soa)

---

## Protocol SoA

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Schedule of Activities** tab → **PROTOCOL**.

**Purpose:** Preview the high-level SoA that goes into the protocol template, for example for export with the OpenStudyBuilder Word ribbon. The Protocol SoA is the first of the three SoA levels described at the top of this page.

**Prerequisites:** Detailed SoA scheduled; eye icons set.

### Quick Guide

::::details Show Quick Guide

:::details Review the Protocol SoA

1. Open **Schedule of Activities** and choose **PROTOCOL** (A).
2. Switch **Split SoA** (B) on to divide a wide table into parts; see **Split the Protocol SoA**.
3. Switch **Show epochs** (C) and **Show milestones** (D) on or off to match the template. Milestones are not set here: a visit is marked as a milestone with the **SoA Milestone** switch under **Additional visit details** in **Define Study** → **Study Structure** → **Study Visits**, or with **Edit in table** on the visit table. See [Protocol SoA Milestones](protocol_SoA_Milestone_row.html).
4. Select **MANAGE FOOTNOTES** (E) to add or link footnotes; see [SoA Footnotes](#soa-footnotes).
5. Select the download icon (F) to export.
[![Protocol SoA](/images/user_guides/guide_activities_15_protocol_soa.png)](/images/user_guides/guide_activities_15_protocol_soa.png)

:::

:::details Split the Protocol SoA

1. In **PROTOCOL**, switch **Split SoA** (A) on. The text (B) explains that the selected visits become the first visits of new tables in the protocol document, and a row of visit buttons (C) appears.
[![Split SoA switched on](/images/user_guides/guide_activities_44_split_soa_on.png)](/images/user_guides/guide_activities_44_split_soa_on.png)
2. Select the visit where the new table is to start, for example **V9**. The split is saved at once and no **SAVE** is needed. The button of the split visit turns red and shows a scissors icon (E), with **GO TO** (F) below it, and the **Split SoA** switch (D) is greyed out while a split exists. The table above now ends at the visit before the split visit.
[![Split SoA applied at V9](/images/user_guides/guide_activities_45_split_soa_applied.png)](/images/user_guides/guide_activities_45_split_soa_applied.png)
3. Select **GO TO** (F) to scroll to the new table. It repeats the **Procedure** column and starts with the split visit (G), here **V9**.
[![Second table of the split Protocol SoA](/images/user_guides/guide_activities_46_split_soa_second_table.png)](/images/user_guides/guide_activities_46_split_soa_second_table.png)

:::

:::details Remove a split

1. In **PROTOCOL**, find the red visit button with the scissors icon (E in the second image of **Split the Protocol SoA**).
2. Select the red button. The split is removed at once, without a confirmation, and the table is whole again. The visit button returns to its normal look and the **Split SoA** switch is active again.
[![Protocol SoA after the split is removed](/images/user_guides/guide_activities_47_split_soa_removed.png)](/images/user_guides/guide_activities_47_split_soa_removed.png)

:::
::::

### Experienced

**Do this when:** The protocol table must fit a page layout, or when the SoA needs to be checked before a protocol export.

**Quality checks:**
- Rows shown here match the eye icons in the Detailed SoA.
- Footnote letters appear beside the right items.

**Clarifications:**
- The time unit in the header row follows [SoA Settings](#soa-settings).
- Where the **PROTOCOL - LAB TABLE** option is available, it presents the laboratory assessments separately; see [Protocol Lab Table](#protocol-lab-table).

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| An activity is missing | Hidden in the Detailed SoA | Eye icon | Set it to shown in the Detailed SoA |
| Epoch or milestone rows missing | Switches off | **Show epochs** or **Show milestones** | Switch them on |
| **Split SoA** switch is greyed out | A split already exists | A visit was selected earlier | Select the red visit button to remove the split |

**Undo vs not undoable:** The Protocol SoA is a preview, but a split is saved as soon as a visit is selected. Select the red visit button again to remove the split; no confirmation is asked.

**Check before acting:** Confirm the time unit and baseline in **SoA Settings** before exporting.

### Related topics

- [Detailed SoA](#detailed-soa)
- [Protocol Lab Table](#protocol-lab-table)
- [Operational SoA](data_specifications.html#operational-soa)

---

## Protocol Lab Table

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Schedule of Activities** tab → **PROTOCOL - LAB TABLE**.

> [!NOTE]
> This feature is controlled by a feature flag and may not be available in every environment. The **PROTOCOL - LAB TABLE** option is only shown when the flag is on.

**Purpose:** Present the laboratory assessments of the study as a separate protocol table. The activities and their scheduling come from the Detailed SoA and cannot be edited here; footnotes can be created and linked here. Only activities whose **Activity group** is **Laboratory Assessments** are listed.

**When to use:** To check the laboratory assessments in one overview, or to export them for a protocol laboratory table.

**Prerequisites:** Laboratory activities are selected and scheduled in the Detailed SoA.

### Quick Guide

:::details Show Quick Guide

1. Open **Schedule of Activities** and choose **PROTOCOL - LAB TABLE** (A).
2. Review the laboratory groups and their parameters. Each laboratory group (for example Biochemistry, Haematology or Urinalysis) is listed in the **Laboratory assessments** column, with its tests in the **Parameters** column.
3. Switch **Show visit structure** (B) on to add the visits where the laboratory assessments are performed. The visit short name, study day or week (following the time unit in SoA Settings) and visit window are shown above the table, and an **X** marks each visit where a parameter is assessed.
4. Select **MANAGE FOOTNOTES** (C) to open the **Manage footnotes** panel (E). **CREATE FOOTNOTE** (F) starts a new footnote; the panel also links, edits and removes footnotes. The footnotes are saved with the study; the steps are described in [SoA Footnotes](#soa-footnotes).
[![Manage footnotes panel on the Protocol Lab Table](/images/user_guides/guide_activities_60_lab_table_footnotes_panel.png)](/images/user_guides/guide_activities_60_lab_table_footnotes_panel.png)
5. A footnote can also be managed from a cell. Click a cell of the table (G): a small **Manage footnotes** panel (H) shows the footnotes linked to the cell, which can be removed with the x on their chip, and **Add footnote** adds an existing footnote to the cell. Click the cell again, or the x in the panel, to close it.
[![Footnotes of a cell](/images/user_guides/guide_activities_61_lab_table_cell_footnotes.png)](/images/user_guides/guide_activities_61_lab_table_cell_footnotes.png)
6. Select the download icon (D) to export. The menu offers CSV, EXCEL and DOCX.
[![Protocol laboratory table](/images/user_guides/guide_activities_17_protocol_lab_table.png)](/images/user_guides/guide_activities_17_protocol_lab_table.png)

:::

### Experienced

**Do this when:** The protocol needs a dedicated laboratory table, or the laboratory schedule must be checked separately from the rest of the SoA.

**Quality checks:**
- With **Show visit structure** on, only the visits that have laboratory assessments are listed. The visit numbers therefore do not run in sequence.
- Footnote letters appear beside the right laboratory groups and parameters.

**Clarifications:**
- **Show visit structure** is saved with the study as an SoA preference, so the choice applies to everyone who opens the table and to the exports. The switch sits on this table, not in [SoA Settings](#soa-settings).
- The time unit follows [SoA Settings](#soa-settings).

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| **PROTOCOL - LAB TABLE** is not shown | Feature is switched off | The `soa_protocol_lab_table` feature flag is off | Ask the OpenStudyBuilder administrator to switch the flag on |
| A laboratory parameter is missing | Outside the laboratory table's grouping, not selected or not scheduled | The activity's **Activity group** is not **Laboratory Assessments**, or the activity is not selected or scheduled | Check the **Activity group** on **Study Activities** and choose **Laboratory Assessments** where available, then check its scheduling on the [Detailed SoA](#detailed-soa) |
| Fewer visits than in the Detailed SoA | Visits without laboratory assessments are left out | **Show visit structure** shows laboratory visits only | Expected; use the Detailed SoA for the full visit list |

**Undo vs not undoable:** Activities and scheduling are not changed here. The **Show visit structure** switch is saved at once and can be switched back. Footnotes are created, edited, linked and removed here and are saved with the study; removing a footnote is not reversible from the panel (see [SoA Footnotes](#soa-footnotes)).

### Related topics

- [Protocol SoA](#protocol-soa)
- [Detailed SoA](#detailed-soa)

---

## Complexity Score

**Where to find it:** **Studies** → select study → **Define Study** → **Study Activities** → **Schedule of Activities** tab → **DETAILED**. The score is shown above the SoA table, to the right of the table controls.

> [!NOTE]
> This feature is controlled by feature flags and may not be available in every environment. The score is shown when `complexity_score_calculation` is on; the details view behind the information icon needs `complexity_score_details` as well.

**Purpose:** Give a single number for how demanding the study design is for the investigative site, calculated from the visits and the activities of the study. The score has no unit and is meant for comparing design options of the same study, not as an absolute measure.

**When to use:** To compare design options, or to see which visits and activity subgroups contribute most to the burden.

**Prerequisites:** Study visits and study activities are scheduled in the Detailed SoA.

### Quick Guide

:::details Show Quick Guide

1. Open **Schedule of Activities**, choose **DETAILED** and find **Complexity score** above the table, next to the information icon.
2. Select the information icon to open the details. The title of the dialog repeats the score (A), and a note (C) states how it is calculated.
3. In the **Visits** table (D), review the number of visits of each type (Initial, Follow-up, Physical, Virtual), the burden for the type, and **Count * Burden**, which is the count multiplied by the burden.
4. In the **Activities** table (E), scroll to review the same columns for each activity subgroup. The complexity score is the sum of the total burdens for the visits and the activities.
5. Select the close icon (B) to close the dialog.
[![Complexity score details](/images/user_guides/guide_activities_18_complexity_score.png)](/images/user_guides/guide_activities_18_complexity_score.png)

:::

### Experienced

**Do this when:** The design is changed and the effect on the burden must be understood.

**Quality checks:**
- The score in the details dialog is the same as the score above the table.
- The largest **Count * Burden** values show where the burden of the study is concentrated.

**Clarifications:**
- The score is the sum of three parts: one initial and one follow-up visit, which are always counted; every visit of the study, at a burden that depends on whether the visit is physical (on-site) or virtual; and, for each activity subgroup, its burden multiplied by the number of visits where the subgroup is scheduled. A subgroup counts once per visit, however many of its activities are scheduled.
- Only the site burden is used. The participant burden and the median cost, which are also stored in the burdens library, do not enter the score.
- The visit burdens have default values in the application. The basis of the burden values (for example time per procedure or a published scale) is not documented in the application, so the sponsor or Standards Developer confirms it.
- The burden values are not edited on this page. They are kept under **Administration** → **Complexity Burdens**, which has three tabs: **Study Complexity Scores**, **Activity Subgroup Burdens** (the mapping between activity subgroups and burdens) and **Burdens Library** (the library of site and participant burdens).
- The burden library is read from the **Burdens Library** tab. Opening **Administration** → **Complexity Burdens** requires the `Admin.Read` role, and adding burdens or changing the mapping requires `Admin.Write`. A user without the `Admin.Read` role does not reach the page and asks an administrator for the burden values. Library and study roles do not give this access. The page is also only available when the `complexity_score_calculation` feature flag is on.
- An activity subgroup without a burden mapped is listed in the details with a burden of 0.00 and contributes nothing to the score.

### Troubleshooting

| Symptom | Interpretation | Likely cause | Fix |
|---------|----------------|--------------|-----|
| No complexity score is shown | Feature is switched off | The `complexity_score_calculation` feature flag is off | Ask the OpenStudyBuilder administrator to switch the flag on |
| The score is shown but there is no information icon | Details view is switched off | The `complexity_score_details` feature flag is off | Ask the OpenStudyBuilder administrator to switch the flag on |
| **Administration** → **Complexity Burdens** is not in the menu | Page not available to the user | The user lacks the `Admin.Read` role, or the `complexity_score_calculation` feature flag is off | Ask the OpenStudyBuilder administrator for read access, or to switch the flag on |
| An activity subgroup shows a burden of 0.00 | No burden or a zero burden is mapped | The subgroup is missing from the burden mapping | Ask an administrator to check **Activity Subgroup Burdens** |

**Undo vs not undoable:** The score and its details are read-only; nothing is changed here.

### Related topics

- [Detailed SoA](#detailed-soa)
- [Operational SoA](data_specifications.html#operational-soa)
