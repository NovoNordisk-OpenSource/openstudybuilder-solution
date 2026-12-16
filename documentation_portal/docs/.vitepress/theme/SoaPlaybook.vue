<script setup>
import { ref, reactive, computed, nextTick, onBeforeUnmount } from 'vue'

const steps = [
  {
    title: 'Select the activities',
    where: 'Study Activities tab',
    text: 'Select the activities that belong to the study, from the library or from another study. Each activity gets an SoA group.'
  },
  {
    title: 'Schedule by visit',
    where: 'Schedule of Activities → DETAILED',
    text: 'Tick the visits where each activity takes place, one tick per scheduled occurrence. Then use the eye icon to include a row in the protocol SoA or leave it out. The row stays in the Detailed SoA.'
  },
  {
    title: 'Add footnotes',
    where: 'Schedule of Activities → PROTOCOL → MANAGE FOOTNOTES',
    text: 'Write a footnote and link it to the table cells it explains. The letter appears next to those cells.'
  },
  {
    title: 'Preview the result',
    where: 'Schedule of Activities → PROTOCOL, and Data Specifications → Operational SoA',
    text: 'The Protocol SoA shows the rows chosen for the protocol, with their footnotes. The Operational SoA shows the Activity Instances by visit.'
  }
]

const EYE = 'M12,9A3,3 0 0,0 9,12A3,3 0 0,0 12,15A3,3 0 0,0 15,12A3,3 0 0,0 12,9M12,17A5,5 0 0,1 7,12A5,5 0 0,1 12,7A5,5 0 0,1 17,12A5,5 0 0,1 12,17M12,4.5C7,4.5 2.73,7.61 1,12C2.73,16.39 7,19.5 12,19.5C17,19.5 21.27,16.39 23,12C21.27,7.61 17,4.5 12,4.5Z'
const EYE_OFF = 'M11.83,9L15,12.16C15,12.11 15,12.05 15,12A3,3 0 0,0 12,9C11.94,9 11.89,9 11.83,9M7.53,9.8L9.08,11.35C9.03,11.56 9,11.77 9,12A3,3 0 0,0 12,15C12.22,15 12.44,14.97 12.65,14.92L14.2,16.47C13.53,16.8 12.79,17 12,17A5,5 0 0,1 7,12C7,11.21 7.2,10.47 7.53,9.8M2,4.27L4.28,6.55L4.73,7C3.08,8.3 1.78,10 1,12C2.73,16.39 7,19.5 12,19.5C13.55,19.5 15.03,19.2 16.38,18.66L16.81,19.08L19.73,22L21,20.73L3.27,3M12,7A5,5 0 0,1 17,12C17,12.64 16.87,13.26 16.64,13.82L19.57,16.75C21.07,15.5 22.27,13.86 23,12C21.27,7.61 17,4.5 12,4.5C10.6,4.5 9.26,4.75 8,5.2L10.17,7.35C10.76,7.13 11.37,7 12,7Z'

const visits = ['Screening', 'Day 1', 'Week 4', 'Week 8']

const rows = [
  { name: 'Informed consent', group: 'Screening', ticks: [0] },
  { name: 'Physical examination', group: 'Safety', ticks: [0, 1, 3] },
  { name: 'Blood sample', group: 'Laboratory', ticks: [1, 2, 3] },
  { name: 'Exploratory biomarker', group: 'Laboratory', ticks: [1, 3] }
]

const footnotes = {
  a: 'Performed before dosing.',
  b: 'Fasting for at least 8 hours.'
}

// What the simulated user has done so far; rebuilt from the step operations.
const fresh = () => ({
  mode: 'list',
  preview: false,
  q: '',
  qFocus: false,
  sug: '',
  rows: [false, false, false, false],
  ticks: {},
  off: {},
  notesOn: false,
  nq: '',
  nFocus: false,
  notes: { a: false, b: false },
  marks: {},
  cur: { x: 0, y: 0, vis: false, snap: false, n: 0 }
})
const S = reactive(fresh())

const stage = ref(null)
const index = ref(0)
const playing = ref(false)
const inst = ref(false)

const REDUCED = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

let timers = []
let autoTimer = null
let INST = false
let rid = 0
let stepStart = 0
let pausedAt = null

const later = (ms, fn) => timers.push(setTimeout(fn, ms))
const clearTimers = () => {
  timers.forEach(clearTimeout)
  timers = []
}

async function move(target, ax, ay) {
  const id = rid
  const st = stage.value
  const el = st && st.querySelector(`[data-t="${target}"]`)
  if (!el) return
  await nextTick()
  if (id !== rid) return
  const r = el.getBoundingClientRect()
  const s = st.getBoundingClientRect()
  const x = r.left - s.left + r.width * ax
  const y = r.top - s.top + r.height * ay
  if (!S.cur.vis) {
    S.cur.snap = true
    S.cur.x = x + 60
    S.cur.y = y + 50
    S.cur.vis = true
    await nextTick()
    await new Promise((res) => requestAnimationFrame(() => requestAnimationFrame(res)))
    if (id !== rid) return
    S.cur.snap = false
  }
  S.cur.x = x
  S.cur.y = y
}

// operation builders
const go = (target, ax = 0.5, ay = 0.5) => () => { if (!INST) move(target, ax, ay) }
const click = () => () => { if (!INST) S.cur.n += 1 }
const set = (fn) => () => fn(S)
const type = (key, text, speed) => {
  const fn = (skip = 0) => {
    if (INST) {
      S[key] = text
      return
    }
    for (let k = 1; k <= text.length; k++) {
      if (k * speed > skip) later(k * speed - skip, () => { S[key] = text.slice(0, k) })
    }
  }
  fn.dur = text.length * speed
  return fn
}

function addActivity(t, name, row) {
  const o = []
  let x = t
  o.push([x, go('q', 0.15)])
  x += 550
  o.push([x, click()], [x + 60, set((s) => { s.qFocus = true })])
  x += 300
  o.push([x, type('q', name, 45)])
  x += name.length * 45 + 300
  o.push([x, set((s) => { s.sug = name })])
  x += 350
  o.push([x, go('sug', 0.3)])
  x += 500
  o.push([x, click()])
  x += 150
  o.push([x, set((s) => { s.sug = ''; s.q = ''; s.qFocus = false; s.rows[row] = true })])
  x += 450
  return [o, x]
}

function tickCells(t) {
  const o = []
  let x = t
  rows.forEach((r, ri) => {
    r.ticks.forEach((c) => {
      o.push([x, go(`c${ri}-${c}`)])
      x += 450
      o.push([x, click()], [x + 90, set((s) => { s.ticks[`${ri}-${c}`] = true })])
      x += 380
    })
  })
  return o
}

function addNote(t, letter) {
  const o = []
  let x = t
  o.push([x, go('nq', 0.15)])
  x += 600
  o.push([x, click()], [x + 60, set((s) => { s.nFocus = true })])
  x += 300
  o.push([x, type('nq', footnotes[letter], 35)])
  x += footnotes[letter].length * 35 + 300
  o.push([x, go('nadd')])
  x += 550
  o.push([x, click()], [x + 90, set((s) => { s.notes[letter] = true; s.nq = ''; s.nFocus = false })])
  x += 600
  return [o, x]
}

function opsFor(i) {
  if (i === 0) {
    const all = []
    let x = 300
    rows.forEach((r, ri) => {
      const [o, e] = addActivity(x, r.name, ri)
      all.push(...o)
      x = e + 100
    })
    return all
  }
  if (i === 1) {
    const ticks = tickCells(500)
    const e = 500 + rows.reduce((n, r) => n + r.ticks.length, 0) * 830 + 300
    return [
      [0, set((s) => { s.mode = 'grid' })],
      ...ticks,
      [e, set((s) => { s.mode = 'eye' })],
      [e + 600, go('e3')],
      [e + 1400, click()],
      [e + 1500, set((s) => { s.off[3] = true })]
    ]
  }
  if (i === 2) {
    const [a, x] = addNote(700, 'a')
    const [b, y] = addNote(x, 'b')
    return [
      [0, set((s) => { s.notesOn = true })],
      ...a,
      ...b,
      [y, go('c1-3', 0.8, 0.3)],
      [y + 700, click()],
      [y + 800, set((s) => { s.marks['1-3'] = 'a' })],
      [y + 1500, go('c2-1', 0.8, 0.3)],
      [y + 2200, click()],
      [y + 2300, set((s) => { s.marks['2-1'] = 'b' })]
    ]
  }
  return [[0, set((s) => { s.cur.vis = false; s.preview = true })]]
}

const plan = steps.map((_, i) => {
  const ops = opsFor(i).map((o, k) => [o, k]).sort((a, b) => a[0][0] - b[0][0] || a[1] - b[1]).map((x) => x[0])
  const end = ops.reduce((m, [t, fn]) => Math.max(m, t + (fn.dur || 0)), 0)
  return { ops, ms: end + 1800 }
})

function reset() {
  Object.assign(S, fresh())
}

function render(i, animate) {
  rid += 1
  clearTimers()
  stepStart = Date.now()
  pausedAt = null
  index.value = Math.max(0, Math.min(steps.length - 1, i))
  reset()
  const anim = animate && !REDUCED
  inst.value = !anim
  INST = true
  for (let k = 0; k < index.value; k++) plan[k].ops.forEach(([, fn]) => fn())
  if (!anim) plan[index.value].ops.forEach(([, fn]) => fn())
  INST = false
  if (anim) plan[index.value].ops.forEach(([t, fn]) => later(t, fn))
  else if (typeof window !== 'undefined') nextTick(() => requestAnimationFrame(() => { inst.value = false }))
}

function resume(elapsed) {
  rid += 1
  clearTimers()
  stepStart = Date.now() - elapsed
  plan[index.value].ops.forEach(([t, fn]) => {
    if (t >= elapsed) later(t - elapsed, fn)
    else if (t + (fn.dur || 0) > elapsed) fn(elapsed - t)
  })
}

function stop() {
  playing.value = false
  clearTimeout(autoTimer)
  clearTimers()
  rid += 1
}

function schedule(elapsed = 0) {
  clearTimeout(autoTimer)
  if (!playing.value) return
  autoTimer = setTimeout(() => {
    if (index.value < steps.length - 1) {
      render(index.value + 1, true)
      schedule()
    } else {
      playing.value = false
    }
  }, Math.max(0, plan[index.value].ms - elapsed))
}

function onReset() {
  stop()
  render(0, true)
}

function onStep(n) {
  const forward = n === index.value + 1
  stop()
  render(n, forward)
}

function onPlay() {
  if (playing.value) {
    const elapsed = Date.now() - stepStart
    stop()
    pausedAt = elapsed
    return
  }
  playing.value = true
  if (pausedAt !== null && !REDUCED) {
    const elapsed = pausedAt
    pausedAt = null
    resume(elapsed)
    schedule(elapsed)
    return
  }
  render(index.value === steps.length - 1 ? 0 : index.value, true)
  schedule()
}

function onKey(e) {
  if (e.target.tagName === 'INPUT') return
  if (e.key === 'ArrowRight' && index.value < steps.length - 1) {
    e.preventDefault()
    onStep(index.value + 1)
  } else if (e.key === 'ArrowLeft' && index.value > 0) {
    e.preventDefault()
    onStep(index.value - 1)
  }
}

render(0, false)
onBeforeUnmount(() => {
  stop()
  clearTimers()
  rid += 1
})

const current = computed(() => steps[index.value])
const last = steps.length - 1
const showEye = computed(() => S.mode === 'eye' && !S.preview)
const shownRows = computed(() => rows.map((r, i) => ({ ...r, i })).filter((r) => S.rows[r.i] && !(S.preview && S.off[r.i])))
const stageLabel = computed(() => (S.preview ? 'Protocol SoA' : S.mode === 'list' ? 'Study Activities' : 'Detailed SoA'))
const noteList = computed(() => Object.keys(footnotes).filter((l) => S.notes[l]))
</script>

<template>
  <section
    class="soa-pb"
    :class="{ inst }"
    tabindex="0"
    aria-label="Animated walkthrough: defining the SoA in four steps"
    @keydown="onKey"
  >
    <header class="pb-head">
      <span class="pb-count">Step {{ index + 1 }} of {{ steps.length }}</span>
      <span class="pb-title">{{ current.title }}</span>
    </header>

    <div ref="stage" class="pb-stage" aria-hidden="true">
      <div class="pb-stage-label">{{ stageLabel }}</div>

      <div v-if="S.mode === 'list'" class="pb-toolbar">
        <div class="pb-input" :class="{ focus: S.qFocus }" data-t="q">
          <span v-if="S.q">{{ S.q }}</span>
          <span v-else class="pb-ph">Search the library</span>
          <i v-if="S.qFocus" class="pb-caret" />
        </div>
        <span class="pb-src active">Select from library</span>
        <span class="pb-src">Select from studies</span>
        <span class="pb-src">Create placeholder</span>
        <ul v-if="S.sug" class="pb-sug" data-t="sug">
          <li>{{ S.sug }}<small>Library</small></li>
        </ul>
      </div>

      <div class="pb-scroll">
        <table class="pb-table">
          <thead>
            <tr>
              <th class="pb-name">Activity</th>
              <th v-if="S.mode === 'list'" class="pb-group">SoA group</th>
              <template v-else>
                <th v-for="v in visits" :key="v" class="pb-visit">{{ v }}</th>
              </template>
              <th v-if="showEye" class="pb-eye-col">In protocol</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!shownRows.length">
              <td :colspan="S.mode === 'list' ? 2 : 5" class="pb-empty">No study activities yet</td>
            </tr>
            <tr v-for="r in shownRows" :key="r.name" class="pb-row" :class="{ off: S.off[r.i] }">
              <td class="pb-name">{{ r.name }}</td>
              <td v-if="S.mode === 'list'" class="pb-group"><span class="pb-chip">{{ r.group }}</span></td>
              <template v-else>
                <td v-for="(v, vi) in visits" :key="v" class="pb-cell" :data-t="'c' + r.i + '-' + vi">
                  <span class="pb-tick" :class="{ on: S.ticks[r.i + '-' + vi] }">✓</span>
                  <sup v-if="S.marks[r.i + '-' + vi]" class="pb-fn">{{ S.marks[r.i + '-' + vi] }}</sup>
                </td>
              </template>
              <td v-if="showEye" class="pb-eye-col" :data-t="'e' + r.i">
                <svg class="pb-eye" :class="{ hidden: S.off[r.i] }" viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
                  <path :d="S.off[r.i] ? EYE_OFF : EYE" />
                </svg>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="S.notesOn" class="pb-notes">
        <div v-if="!S.preview" class="pb-note-form">
          <div class="pb-input" :class="{ focus: S.nFocus }" data-t="nq">
            <span v-if="S.nq">{{ S.nq }}</span>
            <span v-else class="pb-ph">Write a footnote</span>
            <i v-if="S.nFocus" class="pb-caret" />
          </div>
          <span class="pb-add" data-t="nadd">ADD</span>
        </div>
        <ul>
          <li v-for="l in noteList" :key="l"><sup>{{ l }}</sup> {{ footnotes[l] }}</li>
        </ul>
      </div>

      <p v-if="S.preview" class="pb-op">Operational SoA: the same visits, with the Activity Instances behind each activity.</p>

      <div
        class="pb-cursor"
        :class="{ vis: S.cur.vis, snap: S.cur.snap }"
        :style="{ transform: 'translate(' + S.cur.x + 'px,' + S.cur.y + 'px)' }"
      >
        <i :key="S.cur.n" class="pb-rip" :class="{ go: S.cur.n > 0 }" />
        <svg viewBox="0 0 20 22" width="20" height="22"><path d="M2 1 L2 16 L5.5 12.5 L8 18.5 L10.5 17.4 L8 11.5 L13 11.5 Z" /></svg>
      </div>
    </div>

    <div class="pb-caption" aria-live="polite">
      <p class="pb-where">{{ current.where }}</p>
      <p class="pb-text">{{ current.text }}</p>
    </div>

    <footer class="pb-controls">
      <button type="button" class="pb-btn ghost" @click="onReset">Reset</button>
      <button type="button" class="pb-btn" :disabled="index === 0" @click="onStep(index - 1)">Prev</button>
      <button type="button" class="pb-btn ghost" :aria-pressed="playing" @click="onPlay">
        {{ playing ? 'Pause' : 'Play' }}
      </button>
      <button type="button" class="pb-btn" :disabled="index === last" @click="onStep(index + 1)">Next</button>
      <span class="pb-dots" role="group" aria-label="Go to step">
        <button
          v-for="(s, i) in steps"
          :key="s.title"
          type="button"
          class="pb-dot"
          :class="{ active: i === index }"
          :aria-label="'Step ' + (i + 1) + ': ' + s.title"
          :title="'Step ' + (i + 1) + ': ' + s.title"
          :aria-current="i === index ? 'step' : undefined"
          @click="onStep(i)"
        />
      </span>
    </footer>
    <p class="pb-disclaimer">Illustration with example data. The left and right arrow keys on the keyboard also move between steps.</p>
  </section>
</template>

<style scoped>
.soa-pb {
  margin: 1.5rem 0;
  padding: 1rem 1.25rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  background: var(--vp-c-bg-soft);
}
.soa-pb:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
.soa-pb.inst *,
.soa-pb.inst *::before {
  transition: none !important;
  animation: none !important;
}
.pb-head {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}
.pb-count {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--vp-c-text-2);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.pb-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--vp-c-brand-1);
}
.pb-stage {
  position: relative;
  min-height: 22rem;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  padding: 0.75rem;
  overflow: hidden;
}
.pb-stage-label {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--vp-c-text-2);
  margin-bottom: 0.5rem;
}
.pb-toolbar {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.6rem;
}
.pb-input {
  display: flex;
  align-items: center;
  min-width: 14rem;
  height: 2rem;
  padding: 0 0.6rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  background: var(--vp-c-bg);
  font-size: 0.85rem;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.pb-input.focus {
  border-color: var(--vp-c-brand-1);
  box-shadow: 0 0 0 3px var(--vp-c-brand-soft);
}
.pb-ph {
  color: var(--vp-c-text-3);
}
.pb-caret {
  width: 1px;
  height: 1.1em;
  margin-left: 1px;
  background: var(--vp-c-text-1);
  animation: pb-blink 1s steps(1) infinite;
}
@keyframes pb-blink {
  50% {
    opacity: 0;
  }
}
.pb-src {
  padding: 0.2rem 0.6rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--vp-c-text-2);
}
.pb-src.active {
  border-color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
}
.pb-sug {
  position: absolute;
  left: 0;
  top: 2.1rem;
  z-index: 3;
  width: 14rem;
  margin: 0;
  padding: 0;
  list-style: none;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  background: var(--vp-c-bg);
  box-shadow: var(--vp-shadow-2);
}
.pb-sug li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 0;
  padding: 0.35rem 0.6rem;
  border-radius: 6px;
  background: var(--vp-c-brand-soft);
  font-size: 0.85rem;
}
.pb-sug small {
  font-size: 0.65rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--vp-c-brand-1);
}
.pb-scroll {
  overflow-x: auto;
}
.pb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  display: table;
  margin: 0;
}
.pb-table th,
.pb-table td {
  border: 1px solid var(--vp-c-divider);
  padding: 0.35rem 0.5rem;
  text-align: center;
  background: transparent;
}
.pb-table th {
  background: var(--vp-c-bg-soft);
}
.pb-table .pb-name {
  text-align: left;
  min-width: 9.5rem;
}
.pb-table th {
  font-size: 0.78rem;
  white-space: nowrap;
}
.pb-table th,
.pb-table td {
  padding-inline: 0.35rem;
}
.pb-empty {
  height: 4.6rem;
  color: var(--vp-c-text-3);
  border-style: dashed !important;
}
.pb-row {
  animation: pb-in 0.45s ease both;
  transition: opacity 0.4s;
}
@keyframes pb-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
.pb-row.off {
  opacity: 0.45;
}
.pb-row.off .pb-name {
  text-decoration: line-through;
}
.pb-chip {
  display: inline-block;
  padding: 0 0.5rem;
  border-radius: 999px;
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  font-size: 0.78rem;
}
.pb-cell {
  position: relative;
  min-width: 3.6rem;
  white-space: nowrap;
}
.pb-tick {
  display: inline-block;
  color: var(--vp-c-brand-1);
  font-weight: 700;
  opacity: 0;
  transform: scale(0.3);
  transition: opacity 0.3s, transform 0.3s;
}
.pb-tick.on {
  opacity: 1;
  transform: scale(1);
}
.pb-fn {
  position: absolute;
  right: 0.45rem;
  top: 0.15rem;
  color: var(--vp-c-danger-1);
  font-weight: 700;
  animation: pb-pop 0.4s ease both;
}
@keyframes pb-pop {
  from {
    opacity: 0;
    transform: scale(0.4);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
.pb-eye {
  vertical-align: middle;
  color: var(--vp-c-brand-1);
}
.pb-eye.hidden {
  color: var(--vp-c-text-3);
}
.pb-notes {
  margin-top: 0.7rem;
  padding: 0.5rem 0.6rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  font-size: 0.82rem;
  color: var(--vp-c-text-2);
}
.pb-note-form {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.pb-note-form .pb-input {
  flex: 1;
  max-width: 24rem;
}
.pb-add {
  padding: 0.25rem 0.8rem;
  border-radius: 6px;
  background: var(--vp-c-brand-1);
  color: var(--vp-c-white);
  font-size: 0.75rem;
  font-weight: 700;
}
.pb-notes ul {
  list-style: none;
  margin: 0.4rem 0 0;
  padding: 0;
  min-height: 2.6rem;
}
.pb-notes li {
  margin: 0;
  animation: pb-pop 0.4s ease both;
}
.pb-notes sup {
  color: var(--vp-c-danger-1);
  font-weight: 700;
}
.pb-op {
  margin: 0.5rem 0 0;
  padding: 0.35rem 0.6rem;
  border-left: 3px solid var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft);
  font-size: 0.82rem;
}
.pb-cursor {
  position: absolute;
  left: 0;
  top: 0;
  z-index: 10;
  width: 20px;
  height: 22px;
  pointer-events: none;
  opacity: 0;
  transition: transform 0.7s cubic-bezier(0.45, 0.1, 0.2, 1), opacity 0.3s;
  filter: drop-shadow(0 2px 3px rgba(0, 0, 0, 0.3));
}
.pb-cursor.vis {
  opacity: 1;
}
.pb-cursor.snap {
  transition: opacity 0.3s;
}
.pb-cursor path {
  fill: #fff;
  stroke: #1b1b1f;
  stroke-width: 1.2;
  stroke-linejoin: round;
}
.pb-rip {
  position: absolute;
  left: -9px;
  top: -9px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid var(--vp-c-brand-1);
  opacity: 0;
}
.pb-rip.go {
  animation: pb-rip 0.45s ease-out;
}
@keyframes pb-rip {
  from {
    opacity: 1;
    transform: scale(0.4);
  }
  to {
    opacity: 0;
    transform: scale(1.9);
  }
}
.pb-caption {
  margin-top: 0.75rem;
  min-height: 5.5rem;
}
.pb-where {
  margin: 0;
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--vp-c-text-2);
}
.pb-text {
  margin: 0.25rem 0 0;
}
.pb-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
.pb-btn {
  padding: 0.35rem 1rem;
  border: 1px solid var(--vp-c-brand-1);
  border-radius: 999px;
  background: var(--vp-c-brand-1);
  color: var(--vp-c-white);
  font-weight: 600;
  cursor: pointer;
}
.pb-btn.ghost {
  background: transparent;
  color: var(--vp-c-brand-1);
}
.pb-btn:disabled {
  opacity: 0.4;
  cursor: default;
}
.pb-btn:focus-visible,
.pb-dot:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
.pb-dots {
  display: inline-flex;
  gap: 0.4rem;
  margin-left: auto;
}
.pb-dot {
  width: 0.8rem;
  height: 0.8rem;
  padding: 0;
  border: 1px solid var(--vp-c-brand-1);
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
}
.pb-dot.active {
  background: var(--vp-c-brand-1);
}
.pb-disclaimer {
  margin: 0.6rem 0 0;
  font-size: 0.75rem;
  color: var(--vp-c-text-3);
}
@media (prefers-reduced-motion: reduce) {
  .pb-row,
  .pb-tick,
  .pb-fn,
  .pb-cursor,
  .pb-notes li {
    transition: none !important;
    animation: none !important;
  }
}
</style>
