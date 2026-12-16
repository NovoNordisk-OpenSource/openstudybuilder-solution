---
outline: deep
---

# Study Data Specifications

**Where to find it:** Studies → Define Study → Data Specifications.

## Purpose

This page shows all study activities and links each one to its activity
instance(s) — the coded specifications used for data collection, SDTM and ADaM.
For each activity–instance link, the data supplier can also be set, and the link marked
as important or linked to a baseline visit. The page also shows how
activities and instances line up against study visits in the Operational SoA
view.

## Concept & definitions

- **Activity** — an action, undertaking or event that is performed or observed
  during the study, according to the study protocol (e.g. a measurement like
  Body Weight, or a procedure like administration of study drug). Activities
  are what appear in the protocol SoA, grouped under an Activity Group and
  Activity Subgroup, and are selected for the study on the
  [Study Activities](userguide_activities.html) page.
- **Data Collection** — an attribute of an activity, indicating whether it is
  expected to collect a value from the subject. **Yes** means the activity
  needs an activity instance for data collection, SDTM and ADaM. **No** is used
  for activities that don't collect data themselves, such as reminders, system
  operators / triggers — these may not need an activity instance.

> [!NOTE]
> **Reminders** are activities that appear in the SoA purely as a prompt for
> site staff or subjects (e.g. "remind subject to fast before visit") — they
> don't produce a data value themselves. **System operators / triggers** are
> activities that mark when an operational or system process should happen
> (e.g. randomization, drug dispensing) rather than record an observation.

- **Activity instance** — a more detailed, coded specification of an activity,
  linked to it from the library. Where the activity is the general concept, the
  activity instance adds the specific codes (topic code, test name code,
  specimen, standard unit, ADaM param code) that data collection, SDTM and ADaM
  processing rely on.
- **Data Supplier / Origin Type / Origin Source** — attributes describing who
  supplies the data for an activity instance and how its values originate.
- **Important flag** — an attribute that can be set on an activity–activity
  instance pair to mark it as important, e.g. for downstream review or
  reporting purposes.
- **Baseline flag** — an attribute that can be set on an activity–activity
  instance pair to link it to one or more baseline visits, marking that
  instance as part of the baseline assessment for the study.

## When to use

Use this page once study activities have been selected on the
[Study Activities](userguide_activities.html) page, to finish specifying them
for downstream use: link each activity to the activity instance(s), data
supplier, and importance/baseline attributes it needs for data collection,
SDTM and ADaM. Then use the Operational SoA tab to verify that specification
against the study's visits, keeping protocol and data-standard specifications
consistent end-to-end, from study design through to submission.

## Page tabs

The page is organised in three tabs.

[![Study Data Specifications tabs](/images/user_guides/data_specifications_00.png)](/images/user_guides/data_specifications_00.png)

| Tab | Use it to… |
| --- | --- |
| **Study Activity Instances** | Review and edit which activity instance(s) each study activity is linked to, and set importance, baseline and data-supplier attributes. |
| **Operational SoA** | See a combined, read-only view of activities, their instances, and the visits/epochs they are scheduled at — for QC of the protocol, CRF, SDTM and ADaM. |
| **Auxiliary Devices** | Record which auxiliary devices (e.g. glucose meters, CGMs, DXA scanners) are used to collect data in the study. |

### Study Activity Instances

**Purpose:** Give each study activity the coded activity instance(s) it needs for
data collection, SDTM and ADaM, and capture the metadata — data supplier, origin,
importance and baseline — that downstream processing relies on.

**When to use:** Work through this tab once activities have been selected on the
Study Activities page, before data collection setup begins, and revisit it
whenever an activity changes, a new instance version is published, or a data
supplier is added.

**Prerequisites:** Study activities are selected on [Study Activities](userguide_activities.html#study-activities); the Activity Instances exist in the library (see [Activity Concepts](../library/activity_concepts.html)).

#### Table content

The tab shows a table containing all study activities, related
instances, and attached attributes. The table has the following column headers:

| Header  | Short explanation   |
|---------|---------------------|
| State/Action | This column indicates the current status of an activity or activity instance, or the action required. Possible states/actions are: Review not needed, Review needed, Reviewed, Add instance, Remove instance, Not applicable |
| Library | Will usually be 'Sponsor' |
| SoA Group | The selected SoA group from the Study Activity |
| Activity Group | The Activity Group, that the selected study activity belongs to, e.g. AE Requiring Additional Data |
| Activity Subgroup | The Activity Subgroup, that the selected study activity belongs to, e.g. Laboratory assessment |
| Activity | The Study Activity in the study, e.g. Albumin |
| Data Collection | Yes or No. No will only be used for reminders or system operators or triggers |
| Activity Instance | The name of the Activity Instance, e.g. Albumin Urine |
| Topic Code | Code used to convert collected data to SDTM, e.g. ALBUMIN_N_URINE |
| Test name code | Displays the test name code item linked to the activity instance |
| Specimen | Displays the specimen activity item linked to the activity instance |
| Standard unit | Displays the standard unit item linked to the activity instance |
| ADaM param Code | The code used in ADaM e.g. ALBU |
| Important | An activity–activity instance pair can be marked as Important by editing the Activity–Instance relationship or by switching the table to edit mode. |
| Baseline visits | Link an activity–activity instance pair to baseline visits by editing the Activity–Instance relationship or by switching the table to edit mode. |
| Data Supplier | Link an activity–activity instance pair to a Data Supplier by editing the Activity–Instance relationship or by switching the table to edit mode. |
| Origin Type | The Origin Type for an activity–activity instance is prefilled with the default value linked to a specific Data Supplier in the library. Change it by editing the Activity–Instance relationship or switching the table to edit mode. |
| Origin Source | The Origin Source for an activity–activity instance is prefilled with the default value linked to a specific Data Supplier in the library. Change it by editing the Activity–Instance relationship or switching the table to edit mode. |

There is one row per activity-instance relation. If an activity has more than one
required activity instance related, then one row will be available for each
activity instance related to the activity. This means that some activities, such
as the Patient Health Questionnaire (PHQ-9), will appear in multiple rows because
a single activity may contain several questions (activity instances).

[![Activity Instance table](/images/user_guides/data_specifications_01.png)](/images/user_guides/data_specifications_01.png)

> [!NOTE]
> Currently, it is not possible to request new activity instances from inside
> OpenStudyBuilder. If needed, this must go through the study Standards
> Developer.

#### Quick Guide

::::details Show Quick Guide

:::details Select Activity Instances for an activity

1. Open **Define Study** → **Data Specifications** and choose the **Study Activity Instances** tab. Find the row of the activity (A) in the table.
[![Study Activity Instances tab](/images/user_guides/guide_activities_53_instances_tab.png)](/images/user_guides/guide_activities_53_instances_tab.png)
2. Select the ellipsis menu (⋮) on the row (B) and choose **Edit Activity - Instance relationship** (C).
[![Row menu of Study Activity Instances](/images/user_guides/guide_activities_54_instances_row_menu.png)](/images/user_guides/guide_activities_54_instances_row_menu.png)
3. The **Edit/Add Activity instance(s)** dialog opens. **Activity Selected** at the top shows the group, subgroup and activity. Tick the checkbox in the first column (D) of each Activity Instance to select. More than one instance can be ticked for an activity. Instances that are not available for the activity are not listed.
4. For each ticked instance, set the details in the columns on the right (E): **Important**, **Baseline flags**, **Data Supplier**, **Origin Type** and **Origin Source**. **Origin Type** and **Origin Source** are prefilled with the defaults of the chosen data supplier.
5. Select **SAVE AS REVIEWED** (F) to save and confirm that the pair meets the study requirements, **SAVE** (H) to save without marking the pair as reviewed, or **CANCEL** (G) to close without saving.
[![Edit Activity instances dialog](/images/user_guides/guide_activities_50_instances_edit_form.png)](/images/user_guides/guide_activities_50_instances_edit_form.png)

:::

:::details Review the table, remove a relationship or see its history

1. The toolbar above the table offers **Search** and **Select rows**, followed by the filter (A) that shows all rows or only the rows with a red or yellow exclamation mark (a newer Activity Instance version is available), **REVIEW ACTIVITY INSTANCE UPDATES** (B), the pencil icon (**Edit in table**) (C), and the filter, column selection, download and history icons (D).
[![Toolbar and state columns of Study Activity Instances](/images/user_guides/guide_activities_55_instances_toolbar.png)](/images/user_guides/guide_activities_55_instances_toolbar.png)
2. Read the **State/Actions** column (E) of each row. The **Reviewed** checkbox (F) marks a pair as reviewed directly in the table. The states and the actions they require are described in [State/Action and Reviewed columns](#state-action-and-reviewed-columns).
3. To edit several rows at once, select the pencil icon (C) and follow the next procedure, **Edit several rows in the table**.
4. To remove a pair, open the row menu (G) and choose **Delete Activity - Instance relationship** (H), then confirm.
5. To see earlier changes to a pair, open the row menu (G) and choose **History** (I).
[![Row menu with delete and history](/images/user_guides/guide_activities_56_instances_row_menu_delete.png)](/images/user_guides/guide_activities_56_instances_row_menu_delete.png)

:::

:::details Edit several rows in the table

1. Select the pencil icon (**Edit in table**) (A) in the toolbar above the table.
[![Pencil icon in the toolbar](/images/user_guides/guide_activities_57_instances_edit_pencil.png)](/images/user_guides/guide_activities_57_instances_edit_pencil.png)
2. The table switches to edit mode. The toolbar shows **SAVE AND CLOSE** (B) and **CANCEL** (C), and the **State/Actions** and **Reviewed** columns and the row menus are hidden.
3. Set the editable columns (D) on each row: tick **Important**, choose the **Baseline visits**, and fill in **Data Supplier**, **Origin Type** and **Origin Source**. Other columns are read-only.
4. Select **SAVE AND CLOSE** (B) to save the changes of all rows at once, or **CANCEL** (C) to discard them.
[![Study Activity Instances in edit mode](/images/user_guides/guide_activities_58_instances_edit_mode.png)](/images/user_guides/guide_activities_58_instances_edit_mode.png)

> [!NOTE]
> Edit in table changes the same values as the **Edit Activity - Instance relationship** dialog, but for many rows without opening a dialog per row. It does not add or remove Activity Instances.

:::

::::

#### State/Action and Reviewed columns

| Color | State/Action | Meaning |
| --- | --- | --- |
| <font style="background-color:green;">Green</font> | Review not needed | Requires no action from the user |
| <font style="background-color:yellow;">Yellow</font> | Review needed | Requires attention from the user; user must verify that the activity–activity instance pair satisfies the study requirements |
| <font style="background-color:green;">Green</font> | Reviewed | No additional action is required by the user, as the activity–activity instance pair has been confirmed as reviewed |
| <font style="background-color:red;">Red</font> | Add instance | Requires action from the user; the activity is expected to be linked with an activity instance |
| <font style="background-color:red;">Red</font> | Remove instance | Requires user action; the activity may only be linked to a single instance at the study level but is currently linked to multiple instances |
| <font style="background-color:grey;">Grey</font> | Not applicable | Requires no action from the user; the activity is not expected to be linked with an activity instance |

Independent of the state or actions, it is advisable to check all content for a
study to make sure that all needs are covered.

Most activity-instance relations are auto-selected and auto-published by basic
rules:

[![Activity Instance rules](/images/user_guides/data_specifications_02.png)](/images/user_guides/data_specifications_02.png)

:::details Show Quick Guide

**To review activity-activity instance pairs and mark them as reviewed**

- Click the **Review needed** or **Add instance** state for that row to open
  the **Edit Activity–Instance relationship** form. The form can also be opened from the
  ellipsis menu (⋮) of the row.
- Make sure the correct activity instance is selected, then click the “SAVE
  AS REVIEWED” button.

  [![Edit Activity-Instance relationship form with the Save as Reviewed button highlighted](/images/user_guides/data_specifications_05.png)](/images/user_guides/data_specifications_05.png)

- Alternatively, once it is verified that the activity–activity instance
  pair meets the study's requirements, tick the **Reviewed** checkbox
  directly in the table.

  [![Reviewed checkbox in the Study Activity Instances table](/images/user_guides/data_specifications_06.png)](/images/user_guides/data_specifications_06.png)

> [!NOTE]
> The Reviewed checkbox cannot be selected while the row is in the Add
> instance, Remove instance, or Not applicable state. It also cannot be
> selected when a newer activity instance version becomes available (red
> exclamation mark) until a decision is made whether to update to it or keep the
> current version.
>
> [![Reviewed checkbox disabled with a newer activity instance version available](/images/user_guides/data_specifications_07.png)](/images/user_guides/data_specifications_07.png)

:::

#### Updating to a New Activity Instance Version

When the activity instance linked to a study activity is superseded by a newer
version in the library, the row is flagged with a red exclamation mark. This
makes it possible to compare what is currently selected at study level against what is now
available at library level, and decide whether to update.

Until a decision is made whether to update or keep the current version, the row's
**Reviewed** checkbox cannot be selected, while the row is marked with a red
exclamation mark icon and the Action/status is **Review needed**.

:::details Show Quick Guide

**Updating an activity instance to its newest library version**

1. Above the table, use the **All** / **red exclamation mark** / **yellow
   exclamation mark** toggle to filter rows: **All** shows every row, the
   **red exclamation mark** filters to rows with a pending update decision,
   and the **yellow exclamation mark** filters to rows where the user previously
   chose to keep the current version.

   [![All / red exclamation mark / yellow exclamation mark filter toggle above the table](/images/user_guides/data_specifications_11.png)](/images/user_guides/data_specifications_11.png)

2. Open the row's ellipsis menu (⋮) for the flagged activity instance, and
   select **Update Instance to new version**.

   [![Row ellipsis menu with Update Instance to new version highlighted](/images/user_guides/data_specifications_08.png)](/images/user_guides/data_specifications_08.png)

3. A form opens showing what would change. Choose **Accept** to update the
   row to the newest library version, or **Decline and keep** to keep the
   current version and mark the row as reviewed.
4. Alternatively, to review all pending updates at once, click the **Review
   activity instance updates** button above the table. This opens a form
   listing every flagged activity instance, so that each one can be decided
   without opening the row's ellipsis menu individually.

   [![Review activity instance updates button](/images/user_guides/data_specifications_09.png)](/images/user_guides/data_specifications_09.png)
   [![Review activity instance updates form listing flagged activity instances](/images/user_guides/data_specifications_10.png)](/images/user_guides/data_specifications_10.png)

:::

#### Study Data Supplier, Origin Source and Origin Type

Data suppliers must first be defined on the Study Data Supplier page (under
Manage Study). If no suppliers are defined at the study level, 'No data
available' will be displayed in the Data Supplier dropdown on the Study Activity
Instances page. Data suppliers are usually linked with a default Origin Type and
Origin Source. Selecting a supplier on the Study Activity Instances page
populates Origin Type and Origin Source with the supplier's defaults, however,
these can be changed manually.

The tables below give short descriptions of origin types and
sources.

| Origin Type | Short definition   |
|---------|---------------------|
| Assigned Value | Data that is either: Determined by individual judgment as provided by an evaluator, or Coded terms supplied as part of a coding process, or Values set independently of any subject-related data value in order to complete a dataset. |
| Collected value | A value that is actually observed and recorded by a person or obtained by an instrument. Note that a collected entry translated to a synonymous controlled term still has a type Collected. |
| Copied value | A field populated by copying a variable from another dataset. |
| Derived value | A value that is calculated by an algorithm or reproducible rule, and which is dependent upon other data values, including data values available within the dataset or externally provided data values. MethodDef must be used to document the algorithm or rule used for a derived value. |
| Protocol value | Data that is defined as part of the study protocol, investigator instructions, standard operating procedures or trial design preparation. |
| Not available | Used when the origin is not available and cannot be determined. Sponsors should specify additional details that may be helpful to the reviewer in the Comments section of the data definition file. |
| Other | Other |

| Origin Source | Short definition   |
|---------|---------------------|
| Clinical Study Sponsor | Clinical data that were actually observed or recorded by study Sponor. |
| Investigator | Clinical data that were actually observed or recorded by Investigator. |
| Study Subject | Clinical data that were actually observed or recorded by Study Subject. |
| Vendor | Clinical data that were actually observed or recorded by Vendor. |

:::details Show Quick Guide

**Setting a Data Supplier, Origin Type and Origin Source**

1. Open the row's ellipsis menu (⋮) for the activity to work on, and
   select **Edit Activity‑Instance relationship**. Alternatively, switch the
   table to edit mode using the pencil icon at the top right above the table.
2. Select a **Data Supplier** from the dropdown — only suppliers already
   defined on the Study Data Supplier page (under Manage Study) are
   available.
3. **Origin Type** and **Origin Source** are pre-filled with the selected
   supplier's defaults. Change either one manually if the default does not
   apply.
4. Select **Save** to apply.

:::

#### Experienced

**Do this when:** The activities of the study are defined and the data collection design is about to start, or the library has published a new Activity Instance version.

**Quality checks:**
- No row is left in the red **Add instance** or **Remove instance** state.
- Rows with a yellow **Review needed** state are checked and marked as reviewed.
- Activities that collect data have a **Data Supplier** and the expected **Origin Type** and **Origin Source**.

**Clarifications:**
- The column list can be changed with the column selection icon. Besides the columns above, the table shows **Library**, **SoA group**, **Activity group**, **Activity subgroup**, **Activity**, **Data collection**, **Activity instance**, **Topic code**, **Test name code**, **Specimen**, **Standard unit** and **ADaM param code**.
- **Baseline flags** and **Baseline visits** list the visits where the parent activity of the instance is scheduled in the Detailed SoA. Marking a visit as the global baseline does not add it to the list; an activity that is not scheduled has an empty selector.
- Instances are ticked as checkboxes in the dialog, so several instances can be selected for one activity in a single save.
- The pencil icon (**Edit in table**) is the quicker route when only **Important**, **Baseline visits**, **Data Supplier**, **Origin Type** or **Origin Source** change for many rows; the dialog is needed to add or remove instances.

**Undo vs not undoable:** Edits to a pair are versioned and can be corrected by editing the pair again; **History** lists the changes. Deleting a relationship asks for confirmation.

### Operational SoA

**Purpose:** Show the operational view of the SoA: the Activity Instances (biomedical concepts) selected for the study, grouped under their study activities and linked to the visits where they are scheduled. Each Activity Instance defines what is collected and how it maps to SDTM (data domain, test code, standard unit) and ADaM (PARAM/PARAMCD), so this tab links the schedule to the SDTM and ADaM specifications. See [Activity Concepts](../library/activity_concepts.html) for how Activity Instances are defined.

> [!NOTE]
> In OpenStudyBuilder, a biomedical concept is an Activity Instance. The Activity Instances are selected on [Study Activity Instances](#study-activity-instances); the Operational SoA presents the result and is not edited here. Auxiliary devices are not shown in the Operational SoA; see [Auxiliary Devices](#auxiliary-devices).

**When to use:** To check the data specification that supports data collection design.

**Prerequisites:** Activity Instances are selected for the study activities (see [Study Activity Instances](#study-activity-instances)).

#### Quick Guide

:::details Show Quick Guide

1. Open **Data Specifications** and choose the **Operational SoA** tab (A).
2. Use **Expand table** (B) to open all rows. Under each study activity, the Activity Instances are listed with the visits where they are scheduled. Where an Activity Instance has a Topic Code and an ADaM Param Code, these are shown alongside.
3. Switch **Show SoA groups** (C) on to include the SoA group level.
4. Select the download icon (D) to export.
[![Operational SoA](/images/user_guides/guide_activities_16_operational_soa.png)](/images/user_guides/guide_activities_16_operational_soa.png)

:::

#### Experienced

**Quality checks:**
- Every activity expected to have an Activity Instance has one selected. Activities in the **Not applicable** state do not require an instance.

**Clarifications:**
- The table contains the information from the **Study Activities** tab, the **DETAILED** SoA and the **Study Activity Instances** tab. It cannot be edited; only the normal page actions and view options are available.
- The top rows show the visit scheduling: epochs, visits, visit window and the timing towards the global anchor visit (baseline). The selected preferred time unit is shown in the grey area above the table.
- The left-hand column shows the hierarchy: SoA group (if switched on), Activity Group, Activity Subgroup, Activity and Activity Instance. The legends of the levels are not implemented.
- Each level can be expanded or collapsed on its own, or all at once with **Expand table**. On the Activity Instance level the Topic Code and ADaM Param Code are shown, and the instance name links to the instance in the library.
- The table can be downloaded in several formats with the download icon in the upper right corner.

**Undo vs not undoable:** Nothing is changed on this tab.

### Auxiliary Devices

> [!NOTE]
> This tab is controlled by the `study_auxiliary_devices` feature flag and may not be available in every environment.

**Purpose:** Record which auxiliary devices are used to collect data in the study, such as blood glucose meters (BGMs), continuous glucose monitors (CGMs) or DXA scanners, together with the SDTM algorithm for each device.

**When to use:** When the study collects data with an auxiliary device, so that the device and its algorithm are available in the study metadata.

**Prerequisites:** The devices exist as terms of the sponsor codelist **Device definitions** in the library (see the second Quick Guide block below).

> [!IMPORTANT]
> Auxiliary devices are not shown in the Operational SoA and are not linked to a single activity or Activity Instance. They are a study-level list. The selected devices, with their algorithms, are passed on in the study metadata listing of the Consumer API (the `auxiliary_devices` field) for downstream use. OpenStudyBuilder stores the algorithm as text and does not evaluate it.

#### Quick Guide

::::details Show Quick Guide

:::details Select, review and remove the devices of the study

1. Open **Define Study** → **Data Specifications** and choose the **Auxiliary Devices** tab. The table (A) has one row per selected device, with the columns **Device**, **Submission value**, **NCI preferred name**, **Definition** and **Algorithm**.
2. Switch **Reorder content** (B) on to change the order of the devices by dragging the rows. The switch only works when no filter or column sort is active on the table.
3. Select the filter, column selection, download and history icons (D) to filter the table, show the extra columns (#, Modified and Modified by), export the table or see the history of all devices.
4. Select the (+) icon (C) to add a device: choose the device in **Select device**, check the read-only **Submission value**, **Sponsor preferred name**, **NCI preferred name**, **Definition** and **Algorithm**, and select **ADD AUXILIARY DEVICE**. A device that is already selected is not offered again.
[![Auxiliary Devices tab](/images/user_guides/guide_activities_51_aux_devices_tab.png)](/images/user_guides/guide_activities_51_aux_devices_tab.png)
5. To remove a device, select the ellipsis menu (A) on its row and choose **Remove device** (B). To see the history of one device, choose **History** (C).
[![Auxiliary device row menu](/images/user_guides/guide_activities_52_aux_device_menu.png)](/images/user_guides/guide_activities_52_aux_device_menu.png)

:::

:::details Define the devices that can be selected

1. Open **Library** → **Code Lists** → **Sponsor** and find **Device definitions** (submission value `DEVICE_DEF`).
2. Open the row menu (⋮) and choose **Show terms**. Each term is one device. The columns include **Submission value**, **Sponsor name**, **NCI Preferred name**, **Definition** and **Algorithm**, which are the values shown in the **Auxiliary Devices** table.
3. To add a device, select the (+) icon on the terms page and fill in the term. To change the name, definition or algorithm of a device, edit the term. The study only selects devices and does not hold its own copy of the values.
4. Approve the device term's sponsor name and attributes before returning to the **Auxiliary Devices** tab and selecting the device. A newly added Draft term cannot be added to the study; edits to a device's name or algorithm must also be approved before the study shows those changes.

:::

::::

#### Experienced

**Do this when:** The study collects data with a device that needs an SDTM algorithm, for example a glucose meter where the result depends on the device type.

**Quality checks:**
- Each device used in the study is listed once.
- The algorithm of each device is checked in the **Algorithm** column before the metadata is used downstream.

**Clarifications:**
- The algorithm is free text that follows the sponsor convention, for example `[diparmcd:src=lb(where=(spdevid))|DEVTYPE='BGM']`.
- Locked study versions are read-only: devices cannot be added, removed or reordered, and the devices selected at the time of the lock are kept.

**Undo vs not undoable:** A removed device can be added again from **Select device**. Removing a device renumbers the remaining ones. **History** lists the changes.

## Common errors

| Symptom | Interpretation | Likely cause | Fix |
| --- | --- | --- | --- |
| Activity shows red "Add instance" | Expected — data collection cannot proceed without one | The activity has no activity instance linked yet | Link an instance via the row's ellipsis menu → Edit Activity-Instance relationship |
| Activity shows red "Remove instance" | Expected — the activity only allows one instance at study level | More than one activity instance is linked to an activity that permits only one | Delete the unwanted activity–instance pair via the ellipsis menu |
| Reviewed checkbox cannot be ticked, or reverts to "Review needed" | Expected — not a defect | Row is in "Add instance" or "Not applicable" state, where the checkbox cannot be set, or it was cleared | Resolve the underlying state first (link an instance, or leave as Not applicable) |
| Data Supplier dropdown shows "No data available" | Expected — no suppliers exist yet at study level | No Data Supplier has been defined on the Study Data Supplier page | Define at least one supplier on the Study Data Supplier page (Manage Study), then return here |
| "Update Instance to new version" is unavailable | Expected — nothing to update | No newer version of the linked activity instance exists in the library | No action needed until the library publishes a new version |
| No instance is listed in the **Edit/Add Activity instance(s)** dialog | Expected — none is available for the activity | No Activity Instance is approved for the library activity | Request the Activity Instance through the study Standards Developer |
| **Baseline flags** or **Baseline visits** shows no data | No scheduled visit is available for this activity instance | The parent activity has no visit scheduling | Schedule the activity at the required visits in the Detailed SoA, then reopen the baseline selector |
| Topic Code or Param Code is empty in the Operational SoA | No instance linked | The Activity Instance is not selected | Select the instance on the **Study Activity Instances** tab |
| Adding a device fails with the message that the term has no approved version | Expected — the term is not approved | The name or the attributes of the device term in the library are still in Draft | Approve the sponsor name and the attributes of the term in the library, then add the device again |
| Adding a device fails with an error | The codelist is missing | The **Device definitions** (`DEVICE_DEF`) codelist does not exist in the environment | Ask the OpenStudyBuilder administrator to load the sponsor codelist |
| The **Auxiliary Devices** tab is not shown | Feature is switched off | The `study_auxiliary_devices` feature flag is off | Ask the OpenStudyBuilder administrator to switch the flag on |
| **Select device** list is empty | Expected — there are no devices to pick | The Device definitions (`DEVICE_DEF`) codelist has no terms | Add the devices as terms of the codelist in the Library |
| **Reorder content** cannot be switched on for auxiliary devices | Expected — rows can only be reordered in their saved order | A filter or a column sort is active on the table | Clear the filters and the sorting, then switch on **Reorder content** |

If this does not resolve the issue, contact the OpenStudyBuilder administrator.

## Related topics / links

- [Study Activities](userguide_activities.html)
- [Protocol SoA](userguide_activities.html#protocol-soa)
- [SoA Settings](userguide_activities.html#soa-settings)
- [CRF Library](../userguides_crf.html)
- [Activity Concepts](../library/activity_concepts.html)
- [Laboratory Data Specification](../reports/laboratory-data-specification.html)
- [Reports and Dashboards](../reports/)
