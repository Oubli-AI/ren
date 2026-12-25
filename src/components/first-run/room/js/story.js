/*
 * The story: every line in it, when it is said, and what each screen shows when. The film, the screens, the people and
 * the page's loading all read it from here.
 */
import { chance } from './choreo.js'

export const BLINK = 1.06 // on for half of it

/** A line being written by hand: what it says from each moment on, and the moments worth remembering. */
function written(seed, steps) {
  const luck = chance(seed), events = [[-1, '']], marks = {}
  let t = 0, text = ''
  for (const [what, value, rate = 24] of steps) {
    if (what === 'at') t = value
    if (what === 'wait') t += value
    if (what === 'mark') marks[value] = t
    if (what === 'type') for (const letter of value) { t += (0.55 + luck() * 0.9) * (letter === '\n' ? 3 : letter === ' ' ? 1.3 : 1) / rate; text += letter; events.push([t, text]) }
    if (what === 'erase') while (text) { t += 1 / 90; text = text.slice(0, -1); events.push([t, text]) }
  }
  return { events, marks, end: t }
}

const open = written(5, [
  ['at', 2 * BLINK + 0.3], ['type', 'Your '], ['mark', 'you'], ['type', 'pitch'], ['mark', 'maya'], ['type', '\nis at four.'], ['wait', 1.15], ['mark', 'one'], ['erase'],
  ['wait', 0.14], ['type', 'So is your\ndaugh'], ['mark', 'ellie'], ['type', 'ter\u2019s\nrecital.'], ['wait', 1.15], ['mark', 'two'], ['erase'],
  ['wait', 0.14], ['type', 'Your son'], ['mark', 'theo'], ['type', '\nhas a test\ntomorrow.'], ['wait', 1.05], ['mark', 'three'], ['erase'],
  ['wait', 0.14], ['type', 'Mom ', 30], ['mark', 'mom'], ['type', 'called.\nMom ', 30], ['mark', 'again'], ['type', 'called.\nMom ', 30], ['mark', 'andAgain'], ['type', 'called.', 30], ['wait', 1.15], ['mark', 'four'], ['erase'],
])

/** When each part of the opening starts. The clock waits at `hold` until the visitor lets go. */
export const AT = { write: 2 * BLINK, keep: open.end + 0.14 }
AT.flood = AT.keep + 2.7; AT.slam = AT.flood + 1.6; AT.room = AT.slam + 1.75; AT.inside = AT.room + 4.15; AT.hold = AT.inside + 1.2; AT.fall = AT.hold + 0.2
AT.home = AT.fall + 2.65; AT.tilt = AT.home + 1.2; AT.zero = AT.tilt + 0.8
AT.hear = AT.zero + 2.5 // the caret becomes the light in Oubli's voice screen,
AT.ask = AT.hear + 0.75; AT.think = AT.ask + 1.7; AT.answer = AT.think + 0.9; AT.clash = AT.answer + 2.3
AT.back = AT.clash + 2.1; AT.leap = AT.back + 0.9; AT.desk = AT.leap + 0.95 // and leaves it again, to stand beside the phone it is on.

/** Then the rest of the day, scene by scene, and how long each lasts. */
export const S = {}
AT.hero = Object.entries({
  context: 7.8, voice: 13.2, people: 8, approve: 6.6, calendar: 4.8, execute: 6.2, documents: 5.2, squad: 16.3, idea: 4.2, build: 8.8, vibe: 6.3, mom: 8.5, tie: 8.2, go: 3.4, route: 8.8,
  four: 5.6, pitch: 6.8, news: 10.2, pizza: 6.6, library: 4.9, last: 5.6,
}).reduce((t, [name, long]) => { S[name] = t; return t + long }, AT.desk + 0.3)
AT.wipe = AT.hero + 0.7; AT.land = AT.wipe + 1.35; AT.bow = AT.land + 1.1; AT.end = AT.land + 2.4

export const LINES = {
  open,
  keep: written(9, [['at', AT.keep], ['type', 'So you write\nit all down.', 28]]),
  zero: written(3, [['at', AT.zero + 0.3], ['type', 'No notes.', 16], ['wait', 1.2], ['erase']]),
  // The evening, written by the same caret that wrote down the day.
  evening: written(7, [
    ['at', S.four + 1.05], ['type', '4:00.\nRow three.', 20], ['at', S.pitch - 0.1], ['erase'],
    ['at', S.pitch + 1], ['type', '5:00.\nThe pitch.', 20], ['wait', 1.75], ['erase'], ['wait', 0.12], ['type', '\u201cWe\u2019ll let\nyou know.\u201d', 22], ['at', S.news - 0.1], ['erase'],
    ['at', S.news + 1], ['type', '6:08.\nOubli calls.', 20], ['at', S.news + 3.15], ['erase'],
    ['at', S.pizza + 0.95], ['type', '6:10.\nPizza with\neveryone.', 21], ['at', S.library - 0.35], ['erase'],
  ]),
}
export function reading({ events }, t) {
  let lo = 0, hi = events.length - 1
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (events[m][0] <= t) lo = m; else hi = m - 1 }
  const still = t - events[lo][0]
  return { text: events[lo][1], on: still < 0.6 || (still - 0.6) % BLINK > BLINK / 2 }
}
/** The last entry of a list of [time, ...] that has begun. */
export const latest = (list, t) => { let i = -1; while (i + 1 < list.length && list[i + 1][0] <= t) i++; return i }

/** The moments something is pressed, said, sent or answered. */
const on = (moments) => Object.fromEntries(Object.entries(moments).map(([name, [scene, n]]) => [name, S[scene] + n]))
export const at = on({
  mark: ['context', 2], window: ['context', 2.1], known: ['context', 2.9],
  voice: ['voice', 1.5], heard: ['voice', 5.2], reply: ['voice', 5.7], tells: ['voice', 6.9], calls: ['voice', 10.2],
  people: ['people', 0.55], asks: ['people', 2], says: ['people', 4.8], ended: ['people', 6.7],
  card: ['approve', 1.6], approve: ['approve', 4.7], approved: ['approve', 5],
  calendar: ['calendar', 0.5], slide: ['calendar', 1.9], moved: ['calendar', 2.7], deck: ['calendar', 4.75],
  execute: ['execute', 0.15], pick: ['execute', 1.9], issue: ['execute', 2], two: ['execute', 3.4], three: ['execute', 4.7], asked: ['execute', 6.1],
  documents: ['documents', 0.15], written: ['documents', 3.4],
  squadTab: ['squad', 2], squad: ['squad', 2.1], type: ['squad', 3.1], typed: ['squad', 5.3], send: ['squad', 5.6], podcast: ['squad', 5.75], hosts: ['squad', 6.2],
  ideaMark: ['idea', 0], idea: ['idea', 0.1], make: ['idea', 4.05],
  build: ['build', 0.05], sendIt: ['build', 2.1], sent: ['build', 2.3], score: ['build', 4.4],
  vibeTab: ['vibe', 2.1], vibe: ['vibe', 2.2], song: ['vibe', 3], sung: ['vibe', 5.3], attach: ['vibe', 6.15],
  mom: ['mom', 0.15], send2: ['mom', 4.4], sent2: ['mom', 4.6], found: ['mom', 6.2],
  live: ['tie', 0.05], camera: ['tie', 0.9],
  go: ['go', 0.05], leave: ['go', 3.2], route: ['route', 0], way: ['route', 0.7], card2: ['route', 4.9],
  rings: ['news', 1.5], near: ['news', 3.2], answer: ['news', 5], news: ['news', 5.4], mail: ['news', 6.5],
  library: ['library', 0], day: ['last', 0.9],
})
AT.voice = at.voice; AT.reply = at.reply

/** The tie is checked at this much of the speed it was filmed at. */
export const SLOW = 0.78

/** The time, and what Oubli is doing, a line at a time. A line with no time is a note coming back: which one, and what it says. */
export const LOG = [
  [AT.desk + 0.2, '3:04', 'Context pieces it together.'],
  [S.voice - 0.1, '3:05', 'You just say it.'],
  [S.people + 0.4, '3:06', 'People calls Maya.'],
  [S.approve + 0.6, '3:07', 'She says yes. You approve.'],
  [S.calendar + 0.4, '3:07', 'Calendar moves the pitch.'],
  [S.execute + 0.15, '3:08', 'Execute preps the pitch deck.'],
  [S.documents + 0.15, '3:09', 'Documents has the answers.'],
  [S.squad + 1.5, '', 'Theo \u00b7 Crimean War test, Friday', 24],
  [S.squad + 2.6, '3:10', 'Squad makes Theo a podcast.'],
  [S.idea + 0.1, '3:14', 'Context has a better idea.'],
  [S.build + 0.05, '3:18', 'Build makes it a game show.'],
  [S.vibe + 1.6, '', 'Ellie \u00b7 Recital, four o\u2019clock', 0],
  [S.vibe + 2.7, '3:21', 'Vibe writes Ellie a song.'],
  [S.mom + 1.6, '', 'Mom \u00b7 Where is the remote?', 5],
  [S.mom + 2.7, '3:24', 'People finds Mom\u2019s remote.'],
  [S.tie + 0.05, '3:31', 'Oubli checks your tie, live.'],
  [S.go + 0.05, '3:33', 'Calendar says go.'],
  [S.route + 0.05, '3:35', 'Route clears the way.'],
  [S.four - 0.2, null],
  [S.library + 1.3, '8:40', 'Library keeps it all.'],
  [AT.hero + 0.1, null],
]
/** Where a visitor can go straight to. */
export const CHAPTERS = [['3:04', AT.back], ['3:06', S.people], ['3:10', S.squad], ['3:21', S.vibe], ['3:33', S.go], ['5:00', S.pitch], ['6:10', S.news]]

/** What you say out loud, and when each word is heard: this is what lines up with the voice. */
export const VOICE = 'Hey Oubli, call Maya and see if we can move the pitch to 5.'
const LONG = [1.2, 2.6, 1.3, 1.9, 0.9, 1, 0.8, 0.9, 1, 1.2, 0.7, 1.3, 0.8, 2.1]
export const HEARD = (() => { const all = LONG.reduce((a, b) => a + b, 0); let sum = 0; return LONG.map((n) => { const t = at.voice + ((at.heard - at.voice) * sum) / all; sum += n; return t }) })()

/** Whatever crosses from one of them to the other: when it leaves, when it arrives, which way, and what it is. */
export const PULSES = [
  [S.people + 0.05, S.people + 1.15, 'laptop', 'Call Maya'],
  [S.approve + 0.45, S.approve + 1.5, 'phone', 'Maya said yes'],
  [at.approved + 0.3, S.calendar + 0.4, 'laptop', 'Approved'],
  [at.sent + 0.95, at.score - 0.1, 'phone', 'Theo wrote back'],
  [S.route + 3.75, at.card2 - 0.05, 'phone', 'Directions'],
]

/** What Oubli says while it looks at your tie, in the film's own seconds. */
export const TIE = [[0.6, 1.36, 'A little to the left.'], [1.44, 2.1, 'Too far.'], [2.45, 9, 'There. Now go.']].map(([a, b, text]) => [at.camera + a / SLOW, at.camera + b / SLOW, text])

/** The pictures of Oubli's own screens, and from when until when each is needed. */
export const PICTURES = [
  ['home', AT.back - 0.6, S.voice + 2], ['context0', at.window - 0.5, S.voice + 2], ['context', at.window, at.people + 1],
  ['maya0', S.voice + 2, at.ended], ['maya', S.voice + 2, at.ended + 0.5], ['wave', S.voice + 2, at.ended + 0.5], ['maya2', at.says, at.calendar + 1],
  ['clash', at.calendar - 0.5, at.moved + 0.5], ['empty', at.calendar - 0.5, at.moved + 0.5], ['moved', at.slide, at.execute + 1], ['project', at.execute - 0.5, at.issue + 0.5],
  ['issue', at.execute, at.documents + 1], ['deck', at.execute, at.documents + 1], ['documents', at.documents - 0.5, at.written + 0.5], ['documents2', at.documents, at.squad + 1],
  ['write0', at.squad - 0.5, at.podcast + 0.5], ['write', at.squad - 0.5, at.podcast + 0.5], ['podcast', at.type, at.build + 1], ['recommends', at.send, at.build + 1],
  ['build', at.idea, at.sent + 0.5], ['game-q0', at.idea, at.vibe + 1], ['game-q1', at.idea, at.vibe + 1], ['build2', at.build, at.vibe + 1],
  ['song', at.vibe - 0.5, at.mom + 1], ['song2', at.vibe - 0.5, at.mom + 1], ['mom', at.mom - 0.5, at.sent2 + 0.5], ['mom1', at.mom, at.found + 0.5], ['mom2', at.sent2, at.live + 1],
  ['live', at.live - 0.5, at.go + 1], ['event', at.live, at.route + 1], ['route', at.go, S.four + 2], ['library', S.pizza + 2, Infinity], ['tablet', AT.hero, Infinity],
]
/** And the moving ones. */
export const CLIPS = [['hosts', at.type, at.build + 1], ['straight', at.live - 0.5, at.go + 1], ['way', at.go, S.four + 1.5]]
