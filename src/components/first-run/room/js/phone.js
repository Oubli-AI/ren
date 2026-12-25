/*
 * What is on the phone: Oubli's voice screen, told by the film's clock what to be at every moment. Where a phone's visit ends,
 * the same screen fills it, and from there on it's the visitor's.
 */
import { createPanel } from './panel.js'
import { AT, HEARD, S, VOICE, at, latest } from './story.js'
import { clamp, nod, ramp } from './choreo.js'

const SMALL = true, READY = { look: 'idle', word: 'Say \u201cHey Oubli\u201d or tap', mic: 'ready' }, TALK = { look: 'speaking', word: 'Speaking', mic: 'stop' }, HEAR = { look: 'listening', word: 'Listening', mic: 'on' }, THINK = { look: 'thinking', word: 'Thinking', mic: 'stop' }
const FORGOT = ['you', 'What am I forgetting?', 0.26], CLASH = ['oubli', 'So is your pitch.\nWant me to fix that?', 0.2], ASKED = ['you', VOICE, 0], ASK = ['oubli', 'Maya says five works. Update the calendar event?', 0.16, SMALL]
/** What it is from each moment on. Anything a line leaves out is off. `say` is who, what, how long a word takes and whether it's small. */
const SCRIPT = [
  [AT.hear - 1, { ...HEAR, clock: '3:04' }],
  [AT.ask, { ...HEAR, clock: '3:04', say: FORGOT, loud: 1.2 }],
  [AT.think, { ...THINK, clock: '3:04', say: FORGOT }],
  [AT.answer, { ...TALK, clock: '3:04', say: ['oubli', 'The recital.\nIt\u2019s at four.', 0.2], loud: 1.3 }],
  [AT.clash, { ...TALK, clock: '3:04', say: CLASH, loud: 1.7 }],
  [AT.back + 0.2, { ...READY, clock: '3:04', say: CLASH }],
  [S.voice + 0.9, { ...HEAR, clock: '3:05', say: ASKED, loud: 4.2 }],
  [at.reply, { ...THINK, clock: '3:05', say: ASKED }],
  [at.tells, { ...TALK, clock: '3:05', say: ['oubli', 'Calling Maya now. I\u2019ll ask you before I move anything.', 0.19], loud: 2.4 }],
  [at.calls, { look: 'thinking', word: 'Calling', mic: 'off', clock: '3:05', call: 1, ring: 1, head: 'Oubli', say: ['oubli', 'Maya Chen', 0.12], aside: 'Asking if the pitch can move to five', beside: 1 }],
  [at.says, { look: 'thinking', word: 'Call ended', mic: 'quiet', clock: '3:06', call: 1, over: 1, head: 'Oubli', say: ['oubli', 'Maya Chen', 0], aside: '0:24', beside: 1 }],
  [at.card, { look: 'listening', word: 'Say \u201cApprove\u201d or tap', mic: 'quiet', clock: '3:07', card: 'maya', show: 1, say: ASK }],
  [at.approved, { ...TALK, clock: '3:07', card: 'maya', show: 1, done: 1, say: ['oubli', 'Done. The pitch is at five.', 0.16, SMALL], loud: 1.3 }],
  [at.idea, { ...READY, clock: '3:18', say: ['oubli', 'Theo has the link.', 0] }],
  [at.score, { ...TALK, clock: '3:20', card: 'score', with: 'theo', show: 1, say: ['oubli', 'Theo wrote back.', 0.16, SMALL], loud: 0.9 }],
  [at.live, { ...READY, clock: '3:35', say: ['oubli', 'Time to go.', 0] }],
  [at.card2, { ...TALK, clock: '3:35', card: 'route', show: 1, say: ['oubli', 'Leave now and you\u2019re early.', 0.16, SMALL], loud: 1.2 }],
  [S.four + 2, { look: 'speaking', word: 'Calling you', mic: 'quiet', clock: '6:08', hail: 1, say: ['oubli', 'Oubli', 0], offer: 'Answer', offered: 1 }],
  [at.answer + 0.12, { ...TALK, clock: '6:08', say: ['oubli', 'You got it!\nMaya just emailed.', 0.2], loud: 1.6 }],
  [at.mail, { ...TALK, clock: '6:08', card: 'email', with: 'maya', show: 1, say: ['oubli', 'You got it!', 0, SMALL], loud: 0.5 }],
  [S.pizza + 3, { ...READY, clock: '8:41', say: ['oubli', 'Good evening, Alex.', 0] }],
  [at.day, { ...READY, clock: '8:41', card: 'day', show: 1, say: ['oubli', 'That\u2019s everything.', 0.16, SMALL], ticks: 1 }],
]
const DAY = [
  ['you', '3:04', 'What am I forgetting?'], ['oubli', '3:04', 'The recital. It\u2019s at four. So is your pitch.'], ['you', '3:05', VOICE], ['call', 'Call with Maya \u00b7 0:24'], ['oubli', '3:06', 'Maya says five works. Update the calendar event?'],
  ['oubli', '3:20', 'Theo wrote back.'], ['oubli', '3:35', 'Leave now and you\u2019re early.'], ['oubli', '6:08', 'You got it! Maya just emailed.'],
]

/** Everything that comes and goes by degrees: how fast, and how long after its moment it starts to come. */
const PACE = { call: [3.6], show: [5, 0.15], ring: [7], beside: [5, 0.7], offered: [5, 0.5], done: [6], over: [4], hail: [5] }
const tracks = Object.entries(PACE).map(([key, [rate, late = 0]]) => {
  const list = [[-1, 0, 0]], value = (t) => { const [from, goal, was] = list[Math.max(0, latest(list, t))]; return goal + (was - goal) * Math.exp(-rate * (t - from)) }
  for (const [from, state] of SCRIPT) { const goal = state[key] ?? 0, was = list[list.length - 1][1]; if (goal !== was) { const t = from + (goal > was ? late : 0); list.push([t, goal, value(t)]) } }
  return [key, value]
})
/** Everything said, from when, and until when: a line that is still there in the next state simply stays. */
const SAYS = []
for (const [from, { say, call }] of SCRIPT) {
  const last = SAYS[SAYS.length - 1]
  if (last && say && last.text === say[1] && !!last.small === !!say[3]) continue
  if (last) last.until ??= from
  if (say) SAYS.push({ who: say[0], text: say[1], each: say[2], small: say[3], at: from + 0.32 + (call ? 0.45 : 0), times: say === ASKED ? HEARD : undefined })
}
const voiced = (s, long) => (s > 0 && s < long ? 0.35 + 0.65 * Math.abs(Math.sin(7.3 * s) * Math.sin(3.1 * s + 0.6)) : 0)
const PRESSES = [at.approve, at.answer]

export function createPhone({ calm = false } = {}) {
  const panel = createPanel({ calm })
  /** The film's own phone at `t`. */
  function draw(t, height = 780) {
    const [from, { say, loud = 0, ticks, ...state }] = SCRIPT[Math.max(0, latest(SCRIPT, t))], values = {}
    for (const [key, value] of tracks) values[key] = clamp(value(t))
    panel.draw({ ...state, ...values, height, now: t, says: SAYS, voice: voiced(t - (say === ASKED ? HEARD[0] : from + 0.32), loud), press: Math.max(...PRESSES.map((when) => nod(t, when - 0.12, when + 0.24, 0.3))), ticks: ticks ? 4 * ramp(t, at.day + 0.5, at.day + 2.1) : 0 })
  }
  return { ...panel, draw, live: createLive(panel) }
}

const LATER = 'Oubli isn\u2019t out yet, so that one has to wait. Leave your email and you\u2019ll be the first to know.'
/** The visitor's own: they can ask it anything, and it says so honestly that it can't yet. */
function createLive(panel) {
  const { el, form, row, keys } = panel, field = form.querySelector('input'), goal = { dock: 0, open: 0 }, value = { dock: 0, open: 0 }, clock = () => performance.now() / 1000
  let up = false, state = READY, says = [], last = 0, high = 780, since = 0
  function be(next, who, text, small) {
    state = next; since = clock()
    if (text === undefined) return
    for (const s of says) s.until ??= since
    says = [...says.slice(-3), { who, text, small, at: since + 0.15, each: who === 'you' ? 0.05 : 0.09 }]
  }
  const ask = (mail) => { Object.assign(field, mail ? { type: 'email', placeholder: 'you@example.com', ariaLabel: 'Your email', autocomplete: 'email' } : { type: 'text', placeholder: 'Ask Oubli anything', ariaLabel: 'Ask Oubli anything', autocomplete: 'off' }); field.value = '' }
  function answer(text) {
    setTimeout(() => { if (!up) return; goal.dock = 1; be(TALK, 'oubli', text, SMALL); setTimeout(() => { if (up && state === TALK) state = { ...READY, word: 'Oubli' } }, 3200) }, 1100)
  }
  function tick() {
    if (!up) return
    const now = clock(), step = Math.min(now - last, 0.1); last = now
    for (const key in goal) value[key] += (goal[key] - value[key]) * (1 - Math.exp(-step * 6))
    panel.draw({ ...state, clock: new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).replace(/ [AP]M$/, ''), now, says, lines: DAY, height: high, ...value, voice: state === TALK ? voiced(now - since, 3) : 0 })
    requestAnimationFrame(tick)
  }
  form.addEventListener('submit', (e) => {
    e.preventDefault()
    const text = field.value.trim()
    if (!text) return field.focus()
    if (field.type === 'email') {
      const good = field.checkValidity()
      if (good) { field.blur(); ask(true) }
      return be(TALK, 'oubli', good ? 'This is a preview, so nothing was sent.' : 'That doesn\u2019t look like an email yet.', SMALL)
    }
    goal.open = 0; be(THINK, 'you', text, text.length > 60); ask(true); answer(LATER)
  })
  row.addEventListener('click', () => { if (up) goal.open = goal.open ? 0 : 1 })
  keys[0].addEventListener('click', () => { if (up) field.focus() })
  // Nobody is on the other end of this one yet, and it says so.
  keys[1].addEventListener('click', () => { if (up && field.type === 'text') { be(HEAR); ask(true); answer(LATER) } else if (up) field.focus() })
  return {
    get up() { return up },
    /** How tall the screen is, in its own pixels. */
    size(h) { high = h },
    show(on) {
      if (on === up) return
      up = on; el.toggleAttribute('data-yours', on)
      if (!on) { field.blur(); return }
      goal.dock = goal.open = value.dock = value.open = 0; last = clock(); says = []; ask(false)
      be(READY, 'oubli', 'Good evening. What can I take off your mind?')
      tick()
    },
  }
}
