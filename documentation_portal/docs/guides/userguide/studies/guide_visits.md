# Study Structure - Study Visits

**Where to find it:** Studies → Define Study → Study Structure → Study Visits.

<!-- Editorial status: revised from the current OSB source and supported by annotated application screenshots. -->

## Purpose

Study Visits defines the visit schedule for a study: visit types, timing references, visit windows, visit groups and the visits included in the Protocol SoA. The schedule supports the assignment of study activities and the presentation of study timing in downstream documents.

## When To Use

Use Study Visits when defining or maintaining the study's planned data-collection schedule:

- Add scheduled visits and define their timing, windows and contact modes.
- Define multi-day visits and repeating visits using the appropriate scheduling pattern.
- Add event-driven visits or technical placeholders for data collected outside the planned visit schedule.
- Revise a schedule and assess whether existing visit identifiers must be preserved.
- Review epoch associations, protocol visibility and milestone settings before using the visits in the SoA.

This page defines visit entries and their scheduling attributes. Assigning activities to those visits is covered in [Study Activities](./userguide_activities.md).

## Concept & definitions

| Concept | Definition |
|---|---|
| **Study visit** | An entry representing a planned participant visit, event-driven data collection or a technical placeholder. |
| **Visit type** | A controlled-terminology term describing the visit's purpose, such as Information or Early discontinuation. It is not the scheduling class. |
| **Visit Class / Visit Subclass** | Categories describing scheduling behaviour. The class distinguishes scheduled, technical Unscheduled, technical Non-visit and manually defined visits; subclasses distinguish single, group-anchor, additional sub-visit and repeating patterns. |
| **Epoch** | A study period with which a visit can be associated. Epoch Allocation Rule separately describes how a participant's visit is allocated to a period. |
| **Contact mode** | How the participant contact takes place. It also sets the prefix of a generated visit short name: **V** for an on-site visit, **P** for a phone contact and **O** for a virtual visit. The technical Unscheduled and Non-visit placeholders always use **V**. Generated names require one of these three contact modes; any other term is rejected with the error "Unrecognized visit contact mode passed". |
| **Global anchor visit** | The study's common timing reference, with Timing fixed at zero. Only one visit can be the global anchor; it need not be the first visit chronologically. |
| **Time reference / Timing** | Time reference identifies the reference point; Timing is the visit's numeric offset from it. Negative offsets place the visit before that reference; positive offsets place it after. |
| **Expected timing** | An expected position used to order applicable visits in the schedule. It does not specify when an unscheduled event will actually occur. |
| **Visit window** | The permitted minimum and maximum variation around planned timing, with a unit. Fixed technical placeholder values are not a clinical attendance window. |
| **Visit group / Anchor visit in visit group** | A multi-day visit and its reference visit day. Additional sub-visits are timed relative to that group anchor and share its visit number, with distinct suffixes and unique numbers. The group anchor defines timing within the group; the global anchor provides the study-level reference. |
| **Collapsible visit group** | A grouping used for SoA presentation, not the same as a multi-day visit group. |
| **Repeating visit** | A visit representing repeated occurrences rather than a fixed set of separately scheduled visits. |
| **Manually defined visit / Manual mode** | A manually defined visit is one visit with explicitly entered identifiers in Assisted mode. Manual mode is a study-level setting for explicitly managing identifiers and order across new and existing visits. |
| **SoA Milestone** | A visit marker used in the Protocol SoA milestone presentation when the corresponding display option is enabled. |

## Timeline View

**Timeline View** (**A**) is the default view when opening Study Visits. It presents visits grouped by epoch and visit type, with rows for **Study Day**, **Study Week** and **Visit window**. Use horizontal scrolling or the left/right arrow buttons when the schedule extends beyond the visible area. [Table View](#table-view) is available from the view switch (**B**).

[![Timeline View (A) and Table View (B) with Add visit (C), Duplicate (D), Delete (E) and Settings (F) controls highlighted](/images/user_guides/annotated-study-visits-10-navigation-timeline.png)](/images/user_guides/annotated-study-visits-10-navigation-timeline.png)

Hover over an icon button to display its tooltip:

| Control | Use in Timeline View |
|---|---|
| **Add visit** (plus icon, **C**) | Open a new visit form. When no visits exist, an Add visit button is also shown in the empty-state area. See [How to add a single scheduled visit/global anchor visit](#how-to-add-a-single-scheduled-visitglobal-anchor-visit) for instructions. |
| **Duplicate** (**D**) | Open the duplication dialog for an eligible selected visit. The same action is available by right-clicking that visit. See [How to duplicate a visit?](#how-to-duplicate-a-visit) for instructions. |
| **Delete** (delete icon, **E**) | Delete the selected visit after confirmation. The right-click menu labels this operation **Remove**. See [How to delete a visit?](#how-to-delete-a-visit) for instructions. |
| **Settings** (gear icon, **F**) | Review the study's visit mode (Assisted or Manual) and **Baseline shown as time 0**. Both settings apply to the whole study and are independent of the selected view. **Baseline shown as time 0** is shared with the Schedule of Activities settings; see [Timing And Study Day](#timing-and-study-day) for the display conventions. |

Select a visit's short name (**A** in the image below) to open its form. The selected visit is highlighted and becomes the target for the toolbar's Duplicate and Delete actions.

[![Selected visit V1 (A) in Timeline View with the open form's Close control (B) highlighted](/images/user_guides/annotated-study-visits-11-navigation-open-form.png)](/images/user_guides/annotated-study-visits-11-navigation-open-form.png)

To close the visit form and return to the timeline, select **Close** (**X CLOSE**, **B** in the image above) at the top right of the form. This does not delete the visit or save pending edits. Save changes first if they must be retained. If an unsaved-changes confirmation appears, **Cancel** keeps the form open; **Continue** discards the pending edits and closes it.

New visits can be added in Timeline View or by adding a row in Table View edit mode. Some visit options are available only in Timeline View (the **Global anchor visit** switch, **Expected timing** and **Visit suffix** cannot be set in Table View). See [Adding a visit in assisted mode](#adding-a-visit-in-assisted-mode) for setup guidance.

### Adding a visit in assisted mode

**Assisted mode** is used by default for study visits. Its purpose is to maintain consistent visit names and sequential numbering without requiring each identifier to be entered manually.

OSB recalculates the generated names and numbers when relevant scheduling inputs change. Define the visit's purpose, contact mode and timing, then review the generated identifiers before saving.

Adding a visit follows this sequence: select the study → open Add visit → define the visit → set timing → review names → define the visit window → complete optional details → save and review.

:::details Show Quick Guide: How to add a single scheduled visit/global anchor visit?

### How to add a single scheduled visit/global anchor visit?

A **single scheduled visit** represents one planned participant contact or assessment at a defined point in the schedule. A scheduled visit can also serve as the **Global anchor visit**, providing the common reference for the study's visit timing.

1. Select the plus icon (**Add visit**, **A**). If the schedule is empty, select the empty-state **Add visit** button (**B**).

	[![A Add visit plus icon and B Add visit button highlighted](/images/user_guides/study_visits_add_visit.png)](/images/user_guides/study_visits_add_visit.png)

2. In **Visit definition**, select **Visit type** (**A**) and **Contact mode** (**B**). For a regular single scheduled visit in Assisted mode, leave **Manually defined visit**, **Anchor visit in visit group** and **Repeating visit** off.

	[![Visit definition with A marking Visit type and B marking Contact mode; visit configuration sliders remain visible](/images/user_guides/study_visits_definition.png)](/images/user_guides/study_visits_definition.png)

	In **Timing**, select **Time reference** (**A**), enter **Timing** and select **Time unit** (**B**): days, weeks or years. A negative value places the visit before its reference; a positive value places it after. The example below uses the global anchor as the reference, with Timing `-7` and Time unit days, to schedule the visit seven days before the global anchor. The calculated labels and visit names are shown at **C**.

	If the visit itself is the study's timing reference, turn on the **Global anchor visit** slider instead of entering an offset. **Timing** is automatically set to `0`. Only one visit can be the global anchor; it does not have to be the first visit in the schedule.

	> [!NOTE]
	> **Other sliders explained**
	>
	> | Slider | Description |
	> |---|---|
	> | **Manually defined visit** | Allows a visit to be added with an explicitly entered name, short name and unique visit number, without renumbering subsequent visits. Use it when existing visit identifiers must be preserved. |
	> | **Anchor visit in visit group** | Makes this visit the reference visit day for a visit spanning several days. Additional sub-visits are assigned to its Visit group and timed relative to it; they share its visit number. |
	> | **Repeating visit** | Represents repeated occurrences of the same visit when the number of occurrences is not fixed in advance. Enter either Timing or Expected timing, not both; an optional repeating frequency is available in Additional visit details. |

	In **Visit window** (**D**), enter **Min** and **Max** and select **Unit** to define the permitted variation around the planned timing. Min must be zero or negative. For example, Min `-1`, Max `1` and Unit days allow the visit to take place one day before or after the planned timing. Enter `0` for both values if no variation is intended.

	[![A Time reference, B Timing and Time unit, C calculated labels and visit names, and D Visit window for a visit seven days before the global anchor](/images/user_guides/study_visits_definition_timing.png)](/images/user_guides/study_visits_definition_timing.png)

3. Review **Visit name**, **Visit short name** and **Unique visit number** under **Visit naming** (**C**). For a new regular visit in Assisted mode, these values and the study day/week labels are previewed when the required inputs are complete, as shown at **C**.

4. Select **Show** next to **Additional visit details**. Complete the applicable fields as described in [Additional visit details](#additional-visit-details); select **Hide** to collapse the section again.

5. Select **Save changes** in the bar at the bottom of the page. The new-visit form closes after the visit is added.

	Check the visit's position in **Timeline View**, then select **Table View** to review its name, epoch, type, timing and window. Review protocol visibility and milestone presentation in the Protocol SoA when applicable.

	To add another visit, return to **Timeline View**, select **Add visit**, and repeat steps 2–5 using the appropriate reference.

> [!IMPORTANT]
> In Assisted mode, changing timing or adding scheduled visits can change generated visit names and numbering. Review the entire schedule after changes, particularly when visit identifiers are already used outside OSB.

> [!NOTE]
> To abandon pending form or table edits, select **Discard changes**. Switching views, selecting another visit or closing the form does not save automatically and can prompt for confirmation. Select **Cancel** to stay, or **Continue** to discard changes and leave. Leaving Table View also closes table edit mode.

:::

:::details Show Quick Guide: How to add Visit 0?

### How to add Visit 0?

**Visit 0** is an introductory Information visit at the start of the schedule, for example to explain preparation for subsequent study visits. Its purpose and permitted activities are determined by the study protocol.

1. In **Timeline View**, select the plus icon (**Add visit**) or the **Add visit** button in the empty-state area.

2. Select **Information** as the **Visit type** (**A**) and choose the appropriate **Contact mode** (**B**). Leave **Manually defined visit**, **Anchor visit in visit group** and **Repeating visit** off to add a regular single scheduled visit in Assisted mode.

	[![Visit 0 definition with A marking Information as Visit type and B marking On Site Visit as Contact mode; visit options are off](/images/user_guides/study_visits_visit_0_definition.png)](/images/user_guides/study_visits_visit_0_definition.png)

3. Select the global anchor reference in **Time reference**, enter **Timing** and select **Time unit**: days, weeks or years. Choose an offset that places the Information visit before every other scheduled visit, not merely before the global anchor. For example, if the earliest existing visit is seven days before the global anchor, Timing `-14` with Time unit days places the Information visit earlier.

4. Complete **Min**, **Max** and **Unit** in **Visit window**. Use `0` for both window values if no variation is intended. Review the generated names under **Visit naming**, and expand **Additional visit details** if an epoch association, description or protocol visibility setting is needed.

5. Select **Save changes**.

> [!IMPORTANT]
> OSB assigns Visit 0 automatically only when the first visit in the calculated schedule has the configured Information visit type. Selecting Information for a later visit does not make it Visit 0.

:::

:::details Show Quick Guide: How to add an early discontinuation visit?

### How to add an early discontinuation visit?

An **early discontinuation visit** represents the assessments needed when a participant stops study treatment or leaves the study earlier than planned. Use it to distinguish this data collection from the scheduled end-of-treatment or end-of-study visit.

1. In **Timeline View**, select the plus icon (**Add visit**).

2. In **Visit definition**, select **Early discontinuation** as the **Visit type** (**A**) and choose the appropriate **Contact mode** (**B**).

3. In **Timing**, select an existing scheduled single visit or visit-group anchor in **Time reference** (**C**). Enter **Visit suffix** (**D**) to distinguish the early discontinuation visit from its reference and other visits sharing that visit number. The example uses Visit 10 as the reference and `A` as the suffix. **Time unit** is required, and the reference must be an eligible visit; a visit that is itself an Early discontinuation, Unscheduled or Non-visit visit cannot be selected. A suffix already used with the same visit number is rejected.

	**Timing** is fixed at `0`, and **Visit window** uses the technical placeholders `-9999` and `9999`. Select the window **Unit** in **Visit window**, which is also required. These values support the visit's association with its reference; they do not define a planned occurrence or a clinical attendance window.

	[![Early discontinuation visit with A Visit type, B Contact mode, C Time reference Visit 10 and D Visit suffix value A highlighted](/images/user_guides/study_visits_early_discontinuation.png)](/images/user_guides/study_visits_early_discontinuation.png)

4. Review the generated **Visit name**, **Visit short name** and **Unique visit number** under **Visit naming**. Select **Show** next to **Additional visit details** if an epoch association, description or protocol visibility setting is needed.

5. Select **Save changes**.

> [!NOTE]
> An early discontinuation visit is event-driven: its timing is not known in advance. Consequently, **Study day**, **Study week** and **Visit window** are not displayed for this visit in **Study Structure** → **Study Visits** → **Timeline View**. The same applies in **Study Activities** → **Schedule of Activities**, in both the **Detailed** and **Protocol** tabs.
>
> In the example, **A** marks the V10A column, with no calculated timing labels or visit-window values.
> [![A marks the early discontinuation visit V10A column without Study day, Study week or Visit window values](/images/user_guides/study_visits_early_discontinuation_timeline.png)](/images/user_guides/study_visits_early_discontinuation_timeline.png)

:::

:::details Show Quick Guide: How to add visits in a visit group?

### How to add visits in a visit group?

Use a visit group in **Assisted mode** when one scheduled visit spans several days. Add and save the group's anchor first, then add the remaining visit days with timing relative to that anchor.

1. Select the plus icon (**Add visit**). In **Visit definition**, select the appropriate **Visit type** (**B**) and **Contact mode** (**C**).

2. Turn on the **Anchor visit in visit group** slider (**A**). Set **Visit suffix** (**D**) to identify the anchor; if left blank, OSB automatically fills it with D1. Set **Time reference** (**E**), **Timing** (**F**) and **Time unit** (**G**) for the anchor's position in the study schedule, then complete **Visit window** (**H**) and any additional details.

	[![Visit-group anchor with A the enabled anchor slider, B Visit type, C Contact mode, D Visit suffix D1, E Time reference, F Timing, G Time unit and H Visit window highlighted](/images/user_guides/study_visits_group_anchor.png)](/images/user_guides/study_visits_group_anchor.png)

3. Select **Save changes**.

4. Select **Add visit** again and complete **Visit type** (**A**) and **Contact mode** (**B**) for the next visit day. In **Visit grouping**, select the saved anchor in **Visit group** (**C**). Leave the **Anchor visit in visit group** slider off for this additional day.

	Selecting the group automatically changes **Time reference** to **Anchor visit in visit group** and locks that reference while the group is selected. Enter the visit's **Timing** relative to the selected anchor, not relative to the global anchor.

	[![Additional visit day with A Visit type, B Contact mode, C Visit group Visit 5, D Visit suffix D3, E Timing 2, F Time unit days and G Visit window highlighted](/images/user_guides/study_visits_group_additional_day.png)](/images/user_guides/study_visits_group_additional_day.png)

5. Enter **Timing** (**E**) and select days as **Time unit** (**F**). For the day after the group anchor, enter `1`; for the following day, enter `2`, as shown in the screenshot above. The example's **Visit suffix** is `D3` (**D**).

	If **Visit suffix** is left blank, OSB fills it automatically according to the visit day relative to the group anchor once the required timing inputs are complete: `1` day after the anchor gives D2, `2` days gives D3, and `3` days gives D4. For a group numbered 5 with short names beginning with V, these become V5D2, V5D3 and V5D4.

6. Complete **Visit window** (**G**) and any additional details. Review the generated **Visit suffix** (**D**), **Visit short name** and **Unique visit number**.

7. Select **Save changes**.

8. If more visit days are needed in the group, repeat steps 4–7 for each additional day, always selecting the same group anchor.

:::

:::details Show Quick Guide: How to add an unscheduled visit?

### How to add an unscheduled visit?

An **Unscheduled visit** represents an additional participant contact or assessment without a fixed planned timing, such as an extra sample collection outside the regular visit schedule. This Quick Guide covers the non-technical visit, rather than the V29500 technical placeholder.

1. Select the plus icon (**Add visit**).

2. In **Visit definition**, select **Unscheduled** as the **Visit type** (**A**) and choose the appropriate **Contact mode** (**B**). Keep the **Technical visit (V29500)** slider (**C**) off.

	[![Unscheduled visit definition with A marking Visit type, B Contact mode and C the Technical visit slider in the off position](/images/user_guides/study_visits_unscheduled_definition.png)](/images/user_guides/study_visits_unscheduled_definition.png)

3. In **Timing**, select **Time unit** (**A**) and enter **Expected timing** (**B**): days, weeks or years. The reference is the global anchor, and the offset determines the visit's position in the schedule. For example, Expected timing `25` with Time unit days places the entry 25 days after the global anchor. Ordinary **Timing** is fixed at `0` and is not entered independently.

	[![A Time unit set to days and B Expected timing set to 25 for the non-technical Unscheduled visit](/images/user_guides/study_visits_unscheduled.png)](/images/user_guides/study_visits_unscheduled.png)

4. Review the generated **Visit name**, **Visit short name** and **Unique visit number**. In **Visit window**, select **Unit**; **Min** and **Max** are fixed technical placeholders (`-9999` and `9999`), not a clinical attendance window. Select **Show** next to **Additional visit details** if an epoch association, description or protocol visibility setting is needed.

5. Select **Save changes**.

> [!NOTE]
> **Expected timing** provides a position for the visit in the schedule. It does not make the visit scheduled or specify when an unscheduled event will actually occur.

:::

:::details Show Quick Guide: How to add a repeating visit?

### How to add a repeating visit?

Use a repeating visit in **Assisted mode** when the same visit can occur repeatedly but the number of occurrences is not fixed in advance.

1. Select the plus icon (**Add visit**).

2. In **Visit definition**, select the appropriate **Visit type** and **Contact mode**. Turn on the **Repeating visit** slider (**A**).

3. In **Timing**, select **Time reference** and **Time unit**: days, weeks or years. Enter either **Timing** (**B**), if the start of the repeating visit has a planned offset, or **Expected timing** (**C**), if only an expected position in the schedule is needed. Leave the other field blank; exactly one of these two fields must be completed.

	[![Repeating visit form with A Repeating visit switched on, B Timing and C Expected timing highlighted](/images/user_guides/annotated-study-visits-03-repeating-timing.png)](/images/user_guides/annotated-study-visits-03-repeating-timing.png)

4. Review the generated **Visit name**, **Visit short name** and **Unique visit number**, and complete **Min**, **Max** and **Unit** in **Visit window**. OSB adds the suffix `.n` to the generated visit name and short name to indicate repetition.

	Select **Show** next to **Additional visit details** and choose **Repeating frequency** (**A**) if an appropriate frequency is available. If the available terms do not describe the intended repetition, leave the frequency blank and explain it in **Visit description** (**B**). Complete any other optional details as needed.

	[![Additional visit details for a repeating visit with A Repeating frequency and B Visit description highlighted](/images/user_guides/annotated-study-visits-04-repeating-frequency.png)](/images/user_guides/annotated-study-visits-04-repeating-frequency.png)

5. Select **Save changes**.

:::

:::details Show Quick Guide: How to add a manually defined visit?

### How to add a manually defined visit?

Use a manually defined visit when an additional visit must be inserted without changing subsequent visit names or numbering. The study remains in **Assisted mode**; **Manually defined visit** applies only to the visit being added.

1. Select the plus icon (**Add visit**).

2. In **Visit definition**, select the appropriate **Visit type** and **Contact mode**. Turn on the **Manually defined visit** slider (**A**).

3. In **Timing**, select **Time reference**, enter **Timing** and select **Time unit**: days, weeks or years. Set the offset to place the visit at the intended point in the schedule.

4. In **Visit naming**, enter **Visit name**, **Visit short name** and **Unique visit number**.

	> [!NOTE]
	> The fields under **Visit naming** are not filled automatically for a manually defined visit, even though the study remains in Assisted mode. Enter **Visit name** (**B**), **Visit short name** (**C**) and **Unique visit number** (**D**) manually, using identifiers that do not conflict with existing visits and are consistent with the visit's chronological position.

	[![Manually defined visit with A the switch enabled, B Visit name, C Visit short name and D Unique visit number highlighted as editable fields](/images/user_guides/annotated-study-visits-05-manually-defined-naming.png)](/images/user_guides/annotated-study-visits-05-manually-defined-naming.png)

5. Complete **Min**, **Max** and **Unit** in **Visit window**. Select **Show** next to **Additional visit details** if an epoch association, description or protocol visibility setting is needed.

6. Select **Save changes**, then review the saved visit identifiers and calculated timing labels, particularly if the preview was incomplete.

:::

:::details Show Quick Guide: How to add a technical non-visit or unscheduled visit?

### How to add a technical non-visit or unscheduled visit?

**V29500 (Unscheduled)** and **V29999 (Non-visit)** are technical placeholders for specifying data collection outside the planned visit schedule and supporting downstream data flows, including SDTM mapping. V29500 represents data collected at an unplanned visit; V29999 represents data not associated with any visit.

1. Select the plus icon (**Add visit**).

2. In **Visit definition**, select the appropriate **Visit type** (**A**) and ensure its **Technical visit** slider (**C**) is on:

	| Visit type | Use | Technical visit slider |
	|---|---|---|
	| **Non-visit** | Data not associated with a scheduled visit. | **Technical visit (V29999)** is switched on automatically; keep it on. In Assisted mode, switching it off saves the visit as an ordinary single visit instead of the V29999 placeholder. |
	| **Unscheduled** | Unscheduled data collection. | Turn on **Technical visit (V29500)**. |

	[![Technical Unscheduled visit with A Visit type, B Contact mode and C the Technical visit switch on](/images/user_guides/study_visits_technical_definition.png)](/images/user_guides/study_visits_technical_definition.png)

	> [!NOTE]
	> When **Technical visit** is on, **Contact mode** (**B**) is automatically set to **Virtual Visit**.

3. Review the generated **Visit name**, **Visit short name** and **Unique visit number**. Non-visit uses short name V29999 and unique number 29999; Unscheduled uses V29500 and 29500. Grouping and timing fields are hidden for both technical placeholders; **Expected timing** is not required.

4. In **Visit window**, select **Unit**. **Min** and **Max** are fixed technical placeholders (`-9999` and `9999`), not a clinical attendance window. Select **Show** next to **Additional visit details** if an epoch association, description or protocol visibility setting is needed. **SoA Milestone** is not available for a technical visit.

5. Select **Save changes**.

:::

### Additional visit details

**Additional visit details** contains optional information about a visit's start and end, study-period association, repeating frequency and presentation in the Protocol SoA. These fields can be completed while adding a visit or when editing an existing visit in Timeline View. The available fields depend on the visit's configuration.

Select **Show** to expand the section. Complete only the fields relevant to the study design, using the guidance below. **Hide** collapses the section without saving the visit.

| Field | How to complete |
|---|---|
| **Visit start rule** | Describe when the visit starts in relation to the sequence of study elements. Review any existing text before updating it. The rule is exported as TVSTRL in the SDTM Trial Visits listing; it is not the visit's numeric timing offset. |
| **Visit end rule** | Describe when the visit ends in relation to the sequence of study elements. The rule is exported as TVENRL in the SDTM Trial Visits listing. It is separate from the visit window, which defines permitted timing variation. |
| **Epoch Allocation Rule** | Select the applicable rule from the configured list to describe the visit's relation to epoch allocation. Leave it blank if no rule is needed. This field is separate from the Epoch selection. |
| **Repeating frequency** | Available only when the Repeating visit slider is on. Select a frequency that matches the intended repetition. If none of the available terms is suitable, leave it blank and describe the repetition in Visit description. |
| **Epoch** | Select the study period with which the visit should be associated. If the required period is missing, define it in Study Epochs before assigning it here. Epoch is optional in the Timeline visit form. |
| **Visit description** | Enter a concise explanation of the visit's purpose or details not covered by the structured fields, such as a repetition pattern that is not available in the frequency list. |
| **Show visit in protocol** | Turn the slider on if the visit should be included in the Protocol SoA, or off if it should be omitted. Inclusion also depends on the visit class, the visit's epoch and the Protocol SoA presentation rules; technical Non-visit and Unscheduled placeholders, and visits associated with the **Basic** epoch, are excluded from the Protocol SoA. The technical placeholders still appear in the Detailed and Operational SoA layouts, regardless of this setting. |
| **SoA Milestone** | Turn the slider on if the visit should be marked for the milestone presentation. This control is not available for technical visits. Milestone display must also be enabled in the Protocol SoA; selecting this slider alone does not display the milestone row. See [Protocol SoA Milestones](./protocol_SoA_Milestone_row.md) for the presentation options. |

:::details Show Quick Guide: How to complete additional visit details?

### How to complete additional visit details?

1. In the visit form, select **Show** next to **Additional visit details**.

2. Review **Visit start rule** (**A**). This describes the condition that marks the start of the visit in relation to the study elements, rather than a day or week offset. If a rule is needed, enter the condition specified by the protocol, for example, "At the start of the treatment element". Review any existing text before changing it. The SDTM Trial Visits listing uses this text as **TVSTRL**.

	[![Additional visit details with A Visit start rule, B Visit end rule, C Visit description and D Show visit in protocol](/images/user_guides/study_visits_additional_details.png)](/images/user_guides/study_visits_additional_details.png)

3. Complete **Visit end rule** (**B**) if an end condition is needed. Enter the condition specified by the protocol, for example, "At the end of the follow-up element". This describes the end of the visit in the sequence of study elements and is exported as **TVENRL** in the SDTM Trial Visits listing. Do not use it to enter the visit window or a numeric timing offset. Leave it blank if no end rule is required.

4. Select **Epoch** (**B**) if the visit should be associated with an existing study period. Use **Epoch Allocation Rule** (**A**) to specify how a participant's visit should be allocated to an epoch, particularly at period boundaries. These fields answer different questions: Epoch identifies the period; the allocation rule explains how to assign the participant's visit to it. Choose the rule that matches the study design. The standard library terms have the following meanings; available terms depend on the configured list.

	| Option | Choose it when |
	|---|---|
	| **Current Visit** | The participant's visit should be allocated to the epoch defined for that visit. |
	| **Previous Visit** | The visit marks the beginning of the next epoch but should be allocated to the preceding epoch. |
	| **Date Current Visit** | Allocation is based on the visit date; a visit on the epoch's start date belongs to that epoch. |
	| **Date Previous Visit** | Allocation is based on the visit date; a visit on the epoch's start date belongs to the preceding epoch. |
	| **Actual Treatment** | Allocation to a treatment epoch depends on the visit date and the participant's actual treatment dates. |

	[![Additional visit details with A Epoch Allocation Rule, B Epoch and C SoA Milestone](/images/user_guides/study_visits_additional_details_epoch.png)](/images/user_guides/study_visits_additional_details_epoch.png)

5. For a repeating visit, select **Repeating frequency** if a listed term describes how often the visit repeats. If no term matches, leave the frequency blank and explain the intended pattern in **Visit description**. The frequency field is available only when **Repeating visit** is on.

6. Use **Visit description** (**C** in the first image) for the purpose or practical context of the visit that is not covered by the structured fields. For example, describe a variable repeating pattern here rather than choosing an inaccurate frequency. Leave the description blank if no additional explanation is needed.

7. Review the presentation controls: **Show visit in protocol** (**D** in the first image) includes or omits the visit from the Protocol SoA, subject to the visit-class restrictions described above. Turn **SoA Milestone** (**C** in the Epoch image) on only if the visit should be marked for the milestone presentation; the Protocol SoA must also be configured to display milestones. Technical visits do not offer the milestone slider.

8. Select **Save changes**.

:::

### Duplicating and Deleting Visits in Timeline View

Creating a new visit is not always necessary. When an eligible visit already exists, duplicate it and adjust the copy. To delete a visit in Timeline View, see [How to delete a visit](#how-to-delete-a-visit). Visits can also be deleted in Table View; see [How to delete a visit in Table View](#how-to-delete-a-visit-in-table-view). For duplication in Table View, see [How to duplicate a visit in Table View](#how-to-duplicate-a-visit-in-table-view).

:::details Show Quick Guide: How to duplicate a visit?

### How to duplicate a visit?

1. Select the source visit in Timeline View, then select **Duplicate** in the toolbar. Alternatively, right-click the visit and select **Duplicate**.

2. Enter **Timing** (**A**) and **Time unit** (**B**) for the copy. In Manual mode, also enter **Visit name**, **Visit short name** and **Unique visit number**.

3. To prepare more copies, select **Add** (**C**) and complete another row. Use the remove icon to remove an unsaved copy row that is not needed.

	[![Duplicate visit dialog with A Timing, B Time unit, C Add and D Save highlighted](/images/user_guides/annotated-study-visits-13-timeline-duplicate.png)](/images/user_guides/annotated-study-visits-13-timeline-duplicate.png)

4. Select **Save** (**D**) and review each row's status: **In progress**, **Saved**, or an error explaining why the copy was not added.

5. For a failed copy, correct its inputs and select **Try again**. Select **Close** when finished.

> [!NOTE]
> Duplicate is available only for eligible visits. The global anchor cannot be duplicated. In Assisted mode, group anchors, manually defined visits, technical visit classes and the Unscheduled, Non-visit and Early discontinuation types are also excluded. In Manual mode, any visit other than the global anchor can be duplicated with explicitly entered names and numbers.

> [!IMPORTANT]
> Copies are saved individually. An error for one copy does not undo copies already saved successfully. Retry only the failed copies.

:::

:::details Show Quick Guide: How to delete a visit?

### How to delete a visit?

1. Select the visit in Timeline View and check that the intended visit is highlighted.

2. Select the delete icon (**Delete**) in the toolbar. Alternatively, right-click the visit and select **Remove**.

3. Review the visit identified in the confirmation dialog. Select **Cancel** to keep it, or **Delete** to confirm. After a successful deletion, the timeline refreshes.

> [!CAUTION]
> Deleting a saved visit is not the same as discarding pending edits, and there is no one-click undo. Review its references, group membership and activity assignments before confirming. If deletion is rejected, read the error and address the reported issue; do not assume the visit has been removed.

:::

## Timing And Study Day

**Timing** is an offset from the selected **Time reference**. **Study day** is calculated relative to the global anchor, whose day is numbered **Day 1**, not Day 0. For example, Timing `21` days relative to the global anchor gives **Study day 22**. Before the anchor, negative study days are retained: an offset of `-7` days gives **Study day -7**.

For a visit-group member, Timing is relative to the group anchor, not directly to the global anchor. In the example below, the group anchor has Timing `21` days from the global anchor and Study day 22; a member `2` days after it has Study day 24.

**Time 0** means that the global anchor is the starting point for counting elapsed days and weeks in the **Study Day** and **Study Week** rows of Timeline View. The [How to enter Manual mode?](#how-to-enter-manual-mode) Quick Guide shows where to find the **Baseline shown as time 0** setting. It changes how these values are displayed; it does not change the visit's **Timing** offset.

- When the setting is off, the rows show the study day and study week numbers, so the global anchor is shown as `1` in both rows. A visit 21 days after the anchor is shown as `22` and `4`.
- When it is on, the rows show elapsed days and weeks, so the global anchor is shown as `0` in both rows. A visit 21 days after the anchor is shown as `21` and `3`.

Timeline View shows these values as plain numbers. Table View shows them as labels in the **Study duration days** and **Study duration weeks** columns (for example, **21 days** and **3 weeks**) and in the **Study day** and **Study week** columns (for example, **Day 22** and **Week 4**). The table always shows both sets of columns, regardless of this setting.

> [!NOTE]
> **Baseline shown as time 0** is a single study-level setting that is also available in the Schedule of Activities settings. Changing it in the Study Visits **Settings** dialog changes it for the Schedule of Activities as well, and the other way round.

## Entering Manual mode

**Manual mode is intended for expert users only.** It is a study-level setting for managing visit identifiers and order explicitly instead of relying on Assisted mode's automatic naming and numbering. Use it when the schedule requires that control. It is different from adding one **Manually defined visit** while the study remains in Assisted mode.

:::details Show Quick Guide: How to enter Manual mode?

### How to enter Manual mode?

1. Select the gear icon (**Settings**) above the visits in either Timeline View or Table View. In the dialog, choose **Assisted** or **Manual** mode (**A**) and review **Baseline shown as time 0** (**B**). This display setting is shared with the Schedule of Activities settings; see [Timing And Study Day](#timing-and-study-day).

	[![Settings dialog with A the Assisted and Manual mode selector and B Baseline shown as time 0 highlighted](/images/user_guides/annotated-study-visits-01-settings.png)](/images/user_guides/annotated-study-visits-01-settings.png)

2. Select **Manual mode** (**A**).
3. Read and select the confirmation checkbox (**B**) acknowledging the restriction on returning to Assisted mode.

	[![Unsaved Manual mode selection with A Manual mode and B the required acknowledgement checkbox highlighted](/images/user_guides/annotated-study-visits-02-manual-mode-confirmation.png)](/images/user_guides/annotated-study-visits-02-manual-mode-confirmation.png)

4. Select **Use Manual mode**.

:::

### What Can Be Done In Manual Mode

| Area | Behaviour |
|---|---|
| **Visit naming** | Enter or update Visit name, Visit short name and Unique visit number explicitly when adding or editing a visit. These three fields are required; OSB does not derive or renumber the identifiers from the schedule. Review their consistency with the other visits. |
| **Visit order** | New visits are appended to the current order. In Timeline View, use the **Drag to reorder** handles to change the order explicitly, rather than relying on timing changes to reposition visits. Reordering is saved immediately, without selecting Save changes. |
| **Editing existing visits** | Edit visits already in the study, including those created in Assisted mode before Manual mode was enabled. Select a visit in Timeline View to open its form, or use **Edit in table** in Table View. Update the applicable fields, including manually controlled names and numbering, and select **Save changes**. |
| **Duplication** | Duplicate an eligible existing visit from either view, entering a name, short name and unique number for each copy. The global anchor cannot be duplicated. New visits can also be added in Timeline View or using **Edit in table** → **Add** in Table View. |

The Timeline form does not offer the automatic visit-group and repeating-visit controls in Manual mode. Manage visit names, numbers and order explicitly; OSB does not automatically correct them while the study is in Manual mode.

### Return To Assisted Mode

OSB allows a return only when **the study has no visits**, or **none of its current visits has been modified since Manual mode was enabled**. Opening or inspecting visits without saving changes does not by itself prevent a return.

> [!WARNING]
> If the study contains a visit created, edited or reordered since Manual mode was enabled, switching back is blocked. This includes copies created through Duplicate and changes saved through Edit in table. **Discard changes** only removes pending edits; it does not undo an earlier save or an immediately saved reorder. Do not delete visits merely to make the study eligible to switch modes.

:::details Show Quick Guide: How to return to Assisted mode?

### How to return to Assisted mode?

1. Open **Settings** and select **Assisted mode**.
2. Read the warning about the return conditions.
3. Select **Save**. If the conditions are not met, OSB rejects the switch and the study remains in Manual mode.

:::

## Table View

Select **Table View** above the visits to review the schedule as a table. It shows the same visits as Timeline View. Eligible visits can be duplicated from a row menu in either mode. In edit mode, existing visits can also be edited and new visits added as rows.

In the navigation image, **A** marks Table View, **B** Settings, **C** **Edit in table**, **D** Filters, **E** Select columns, **F** Export and **G** History.

[![Table View selected (A), Settings (B), Edit in table (C), Filters (D), Select columns (E), Export (F) and History (G) highlighted](/images/user_guides/annotated-study-visits-06-table-edit-toolbar.png)](/images/user_guides/annotated-study-visits-06-table-edit-toolbar.png)

Use **Select columns** (**E**) to choose the attributes to display. Use **Search** to find visits, **Filters** (**D**) to narrow the results, and pagination to move between pages. Select **Export** (**F**) to download a copy for review. Outside edit mode, select a **Visit name** to open its overview and **Close** to return to Study Visits.

[![Study visit overview showing visit details and the Close button](/images/user_guides/study-visits-15-visit-overview.png)](/images/user_guides/study-visits-15-visit-overview.png)

### Table Columns

The named columns below follow the order defined in the application. The selected column layout determines which are visible. The unlabelled action column opens the row menu; it is not included in this list.

:::details Expand for Study Visits table columns

| Column | Description |
|---|---|
| Visit short name | Short visit identifier, generated in Assisted mode or entered explicitly for a manually defined visit or in Manual mode. |
| Visit name | Full visit name. Select it outside edit mode to open the visit overview. |
| Epoch | Study period associated with the visit. |
| Visit type | Controlled-terminology term describing the visit's purpose. |
| SoA Milestone | Whether the visit is marked for the milestone presentation. |
| Visit Class | Scheduling category, such as a scheduled, technical Unscheduled, technical Non-visit or manually defined visit. |
| Visit Subclass | Scheduling pattern: single visit, group anchor, additional sub-visit or repeating visit. |
| Time reference | Reference used to calculate the visit's relative timing. |
| Repeating frequency | Optional frequency for a repeating visit. |
| Anchor visit in visit group | Whether this visit is the anchor of a multi-day visit group. |
| Visit group | Group information for a visit spanning several days. |
| Global anchor visit | Whether this visit is the study's global timing reference. |
| Contact mode | Controlled-terminology term describing the visit contact. |
| Timing | Offset from the selected time reference. |
| Unique visit number | Unique numeric visit identifier. It is generated in Assisted mode, except for manually defined visits, and is entered explicitly in Manual mode. |
| Study duration days | Derived duration relative to the global anchor, expressed in days. |
| Study duration weeks | Derived duration relative to the global anchor, expressed in weeks. |
| Visit window | Minimum and maximum timing offsets with their unit, or technical placeholders for applicable visit types. |
| Collapsible visit group | Group used for SoA presentation, distinct from a multi-day visit group. |
| Show visit | Protocol visibility setting. |
| Visit description | Optional text explaining the visit's purpose or scheduling details. |
| Epoch Allocation Rule | Rule describing allocation of the participant's visit to an epoch. |
| Visit start rule | Text describing when the visit starts in relation to the study elements. |
| Visit end rule | Text describing when the visit ends in relation to the study elements. |
| Study day | Derived study-day label. |
| Study week | Derived study-week label. |
| Week in Study | Week-based label for study timing and applicable template parameters. |
| Modified | Date of the change. Hover over the displayed date to see its full value. |
| Modified by | Username of the author of the change. |

:::

### Edit in table

Select the pencil icon (**Edit in table**) to open the editable layout. The columns change to expose the available inputs; the layout used for review is restored when edit mode is closed.

Several existing rows can be edited before saving. Text fields, dropdowns and checkboxes apply to each row. Use **Save changes** to submit pending edits or **Discard changes** to clear them. See [Saving And Discarding Changes](#saving-and-discarding-changes) for what happens if saving fails.

| Field or group | Editing behaviour |
|---|---|
| **Visit type**, **Contact mode**, **Epoch** | Select the appropriate value from the available terms or study periods. Review the derived values after changes. The **Epoch** list depends on the **Visit Class**: single and manually defined visits offer every study period except **Basic**, whereas the other classes (the technical Unscheduled and Non-visit placeholders) offer only **Basic**. The Timeline form lists all study periods. |
| **Visit Class** | Select a scheduling class where appropriate. Changing the class clears the row's Epoch selection; select the appropriate epoch again if needed. Class changes are subject to the restriction on timing changes below. |
| **Visit name**, **Visit short name**, **Unique visit number** | Editable for an individual Manually defined visit or when the study is in Manual mode. For other Assisted-mode visits, these values are generated and cannot be overwritten directly. Enter unique identifiers consistent with the schedule when manual entry is allowed. |
| **Time reference**, **Timing**, **Time unit** | Available for scheduled and manually defined visit classes. Enter the offset in the selected unit. For an additional sub-visit, the Time reference cell selects its group anchor. The global anchor's time reference cannot be changed here. |
| **Min**, **Max**, **Unit** | Separate visit-window inputs in the editable layout, available for scheduled and manually defined visit classes. Enter a zero or negative minimum and the applicable maximum; do not treat technical placeholder values as a clinical attendance window. |
| **Visit start rule**, **Visit end rule**, **Epoch Allocation Rule**, **Visit description** | Update the text or selection as applicable. See [Additional visit details](#additional-visit-details) for their purpose and completion guidance. |
| **SoA Milestone**, **Show visit** | Use the checkboxes to update the row. Technical Unscheduled and Non-visit classes do not offer milestone editing. Show visit remains subject to Protocol SoA presentation rules. |
| **Study day**, **Study week** and generated timing labels | Calculated values for review, not direct text-entry fields. Update the underlying timing inputs instead. |

Not every Timeline form control is available in the table's editable layout. Use the Timeline form for specialised settings that are not shown, such as Expected timing, Visit suffix or the global-anchor switch.

:::details Show Quick Guide: How to edit visits in Table View?

### How to edit visits in Table View?

1. Select **Table View** (**A**), locate the existing visits and select the pencil icon (**Edit in table**, **C**).

	[![Table View selected (A), Settings (B), Edit in table (C), Filters (D), Select columns (E), Export (F) and History (G) highlighted](/images/user_guides/annotated-study-visits-06-table-edit-toolbar.png)](/images/user_guides/annotated-study-visits-06-table-edit-toolbar.png)

2. Change the relevant text fields, dropdowns or checkboxes. The image marks **Close edit mode** (**A**), the **Visit type** dropdown (**B**) and the **SoA Milestone** checkbox (**C**). Several rows can be edited before saving; the naming fields are editable only under the conditions described above.

	[![Editable table with A Close edit mode, B a Visit type selector and C the SoA Milestone checkbox highlighted](/images/user_guides/annotated-study-visits-07-table-edit-fields.png)](/images/user_guides/annotated-study-visits-07-table-edit-fields.png)

3. If timing needs to change, update **Time reference** (**A**), **Timing** (**B**) or **Time unit** (**C**) for one visit. Wait for the preview and review the resulting identifiers and labels. Save or discard before editing another row's timing.

	[![Horizontally scrolled editable table with A Time reference, B Timing and C Time unit highlighted](/images/user_guides/annotated-study-visits-08-table-timing-fields.png)](/images/user_guides/annotated-study-visits-08-table-timing-fields.png)

4. Select **Save changes** in the bottom bar. Wait for completion and review the confirmation or error message. Saving does not itself close edit mode.

5. If an error appears after some rows have saved, correct the failed or pending rows and select **Save changes** again. Do not assume that earlier successful saves were rolled back.

6. When no pending changes remain, select **Close edit mode**. Review the saved values and check the visit order in Timeline View if timing was changed.

:::

### Adding, Duplicating and Removing Visits

In edit mode, select the plus icon (**Add**) to insert a new row. Complete the applicable fields and select **Save changes**. Use Timeline View to set the **Global anchor visit** switch, enter **Expected timing** or add a **Visit suffix**.

To duplicate an existing visit, open that row's three-dot menu in either mode and select **Duplicate**. To delete an existing visit, open its menu outside edit mode and select **Delete**. **Delete** is offered only while the study is in Draft status (not locked) and you have permission to edit the study. If the option is missing, check those conditions and that edit mode is closed.

:::details Show Quick Guide: How to add a visit in Table View?

#### How to add a visit in Table View?

1. Select the pencil icon (**Edit in table**).

2. Select the plus icon (**Add**) in the table toolbar. A new row is added to the table.

3. Complete the required fields in the new row, including **Visit type**, **Contact mode** and **Visit Class**. In Manual mode, also enter **Visit name**, **Visit short name** and **Unique visit number**. These identifiers are generated in Assisted mode unless the visit is manually defined.

4. Select **Save changes**. For how pending rows are processed if an error occurs, see [Saving And Discarding Changes](#saving-and-discarding-changes).

:::

:::details Show Quick Guide: How to duplicate a visit in Table View?

### How to duplicate a visit in Table View?

1. Select **Table View**. **Duplicate** is available whether or not **Edit in table** is active.

2. Locate the source visit, open its three-dot row menu and select **Duplicate**.

3. Enter **Timing** and **Time unit** for the copy. In Manual mode, also enter **Visit name**, **Visit short name** and **Unique visit number**.

4. To prepare more copies, select **Add** and complete each additional row. Use the remove icon to remove an unsaved copy row that is not needed.

5. Select **Save** and review each row's status: **In progress**, **Saved**, or an error explaining why the copy was not added.

6. For a failed copy, correct its inputs and select **Try again**. Select **Close** when finished; the table refreshes to show the saved copies.

> [!NOTE]
> Duplicate is available only for eligible visits; the global anchor cannot be duplicated. For the mode-specific restrictions, see [How to duplicate a visit?](#how-to-duplicate-a-visit). Copies are saved individually, so retry only failed copies rather than recreating copies already saved successfully.

:::

:::details Show Quick Guide: How to delete a visit in Table View?

### How to delete a visit in Table View?

> [!CAUTION]
> Selecting **Delete** in the table row menu submits the deletion immediately, without a separate confirmation dialog. Check the row before selecting the action. Deleting a saved visit is not the same as discarding pending edits, and there is no one-click undo.

1. Select **Table View**. If editing is in progress, save or discard pending changes, then select **Close edit mode**. Locate the visit and check its name and unique number, together with any references, group membership and activity assignments that may be affected.

2. Open that visit's three-dot row menu and select **Delete**.

3. Wait for the result. A successful deletion displays **Visit deleted**, and the table refreshes. If an error appears, read it and review the refreshed table before retrying.

:::

### Timing Changes And Generated Values

Timing can change a visit's position in the schedule. Once timing-related changes are pending for one row, the corresponding controls in other rows are locked. Save or discard those edits before changing another visit's timing. Other non-timing attributes can still be edited in multiple rows.

In Assisted mode, changing timing, reference or other inputs used to generate identifiers can update the generated names, unique number, study-day/week labels and start rule in the preview. Complete the required inputs, wait for the preview to finish, and review the result before saving. Visits in Manual mode and individual manually defined visits retain their explicitly entered identifiers; check that those identifiers remain consistent with any timing changes.

### Saving And Discarding Changes

One **Save changes** action processes all pending table edits in order, sending one request per row. Rows without timing changes are processed first, then the row with timing changes, and new visits last. If a row fails, processing stops. Earlier rows stay saved; the failed and later rows remain pending. Retrying **Save changes** processes only pending rows; it does not undo earlier successful saves.

**Discard changes** reloads the table and removes pending edits. It does not undo changes already saved. In Manual mode, a successful table edit can prevent a return to Assisted mode; see [Entering Manual mode](#entering-manual-mode).

> [!WARNING]
> **Close edit mode** is not a save action: it reloads the table and clears pending edits. Select **Save changes** to retain edits or **Discard changes** to abandon them before closing edit mode. Save or discard before filtering, paging or otherwise reloading the rows being edited.

### History

Outside edit mode, select **History** from a row menu to open that visit's version history. The option is not offered while **Edit in table** is active, even if no edits are pending; select **Close edit mode** first. The table history control opens **Study visits history** for the full schedule. Select **Close** to return to the table.


## Common errors

| Symptom | Likely cause | What to do |
|---|---|---|
| The **Add** icon is not visible in Table View. | The table is in review mode. **Add** is available only in edit mode. | Select **Edit in table**. If timing edits are pending, save or discard them before adding a new row. |
| Add, edit or other write controls are unavailable. | Missing study write access, a historical study version selected, or visit mode not yet loaded. | Select the current study and check access. If the controls remain unavailable or mode loading fails, contact the administrator. |
| Global anchor visit cannot be enabled. | Another visit is already the global anchor. | Review the existing anchor and timing dependencies before changing it; only one global anchor is allowed. |
| Duplicate is unavailable for a visit. | The visit is not eligible for duplication in the current mode. | Review the restrictions in [How to duplicate a visit?](#how-to-duplicate-a-visit). The global anchor cannot be duplicated. |
| A manually defined visit is rejected. | Its names or unique number conflict with another visit, or its identifiers do not match its chronological position. | Read the validation message, compare the neighbouring visits and correct the affected identifiers. |
| A repeating visit fails timing validation. | Both Timing and Expected timing are filled, or neither is filled. | Complete exactly one of these fields and leave the other blank. |
| A visit-group member is rejected because of timing. | Another day in the same group has the same timing. | Check the selected group anchor and give each visit day a distinct offset relative to it. |
| An Early discontinuation reference or suffix is rejected. | The parent visit is ineligible, the suffix is missing, or that suffix is already used for the same parent visit number. | Select an eligible single visit or group anchor and enter a distinct suffix. |
| Another table row's timing controls are disabled. | One row already has pending timing-related changes. | Save or discard those edits before changing another row's timing; see [Table View](#table-view). |
| Some table edits or copies were saved before an error appeared. | Table saving stops at the first failed row; duplication continues processing the remaining copies. Successful requests remain saved in both cases. | Review every row or copy's status. Correct pending table rows and retry **Save changes**, or select **Try again** only for failed copies. Previously saved changes remain. |
| Returning to Assisted mode is rejected. | A current visit was created, edited or reordered after Manual mode was enabled. | Review [Return To Assisted Mode](#return-to-assisted-mode). Discarding pending edits does not undo earlier saves; do not delete visits merely to enable switching modes. |

If the issue remains after checking the relevant inputs and study context, contact the OpenStudyBuilder administrator with the error message and the operation attempted. Avoid including sensitive study information in externally shared screenshots.

## Related Topics

- [Study Structure](./guide_study_structure.md)
- [Protocol SoA Milestones](./protocol_SoA_Milestone_row.md)
- [Study Activities](./userguide_activities.md)
- [Study Data Specifications](./data_specifications.md)
- [Manage Studies](./manage_studies.md)