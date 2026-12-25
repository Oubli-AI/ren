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

/** When each scene starts. The clock waits at `hold` until the visitor lets go, and at `reply` for the voice to finish. */
export const AT = { write: 2 * BLINK, keep: open.end + 0.14 }
AT.flood = AT.keep + 2.7; AT.slam = AT.flood + 1.6; AT.room = AT.slam + 1.75; AT.inside = AT.room + 4.15; AT.hold = AT.inside + 1.2; AT.fall = AT.hold + 0.2
AT.home = AT.fall + 2.65; AT.tilt = AT.home + 1.2; AT.zero = AT.tilt + 0.8; AT.ask = AT.zero + 2.5; AT.send = AT.ask + 2; AT.answer = AT.send + 0.5
AT.back = AT.answer + 4.4; AT.leap = AT.back + 1.75; AT.desk = AT.leap + 0.95

export const LINES = {
  open,
  keep: written(9, [['at', AT.keep], ['type', 'So you write\nit all down.', 28]]),
  zero: written(3, [['at', AT.zero + 0.3], ['type', 'No notes.', 16], ['wait', 1.35], ['erase']]),
  ask: written(8, [['at', AT.ask + 0.72], ['type', 'what am I forgetting?', 26]]),
}
export function reading({ events }, t) {
  let lo = 0, hi = events.length - 1
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (events[m][0] <= t) lo = m; else hi = m - 1 }
  const still = t - events[lo][0]
  return { text: events[lo][1], on: still < 0.6 || (still - 0.6) % BLINK > BLINK / 2 }
}
/** The last entry of a list of [time, ...] that has begun. */
export const latest = (list, t) => { let i = -1; while (i + 1 < list.length && list[i + 1][0] <= t) i++; return i }

/**
 * The afternoon keeps time with the caret, which swings between the laptop and the phone once a beat: left on the even
 * beats, right on the odd. What is pressed on the laptop is pressed on an even one, and on the phone on an odd one.
 */
export const TICK = 0.6
export const beat = (n) => AT.desk + n * TICK
export const ON = {
  orb: 6, facts: [7.4, 8.6, 9.8, 11, 12.2, 13.8], listen: 15.4, voice: 17.4, heard: 26.2, reply: 26.8,
  people: 30, asks: 32.2, says: 38, ended: 40, text: 42, approve: 47, approved: 47.4, done: 48.4, read: 50.2,
  calendar: 54, slide: 56.8, moved: 58, execute: 62, card: 66, two: 70, three: 72.4, documents: 76,
  squad: 84, fly: 85.5, type: 87, typed: 93, send: 94, pod: 95.2,
  idea: 114, build: 120, game: 124.6, tap: 129, won: 129.4, over: 132.6,
  mom: 136, text2: 143.8, approve2: 149, remote: 149.4, read2: 152.6,
  vibe: 156, discover: 162, tie: 167.4, camera: 169.6, straight: 178, events: 180, sheet: 181, directions: 186, drive: 186.3, lid: 199,
}
export const at = Object.fromEntries(Object.entries(ON).map(([name, n]) => [name, Array.isArray(n) ? n.map(beat) : beat(n)]))
AT.voice = at.voice; AT.reply = at.reply
AT.lid = at.lid; AT.four = beat(ON.lid + 2.2); AT.later = AT.four + 1.7; AT.evening = AT.later + 2.4; AT.hero = AT.later + 4.4
AT.headline = AT.hero + 1.15 // the caret writes it,
AT.aside = AT.headline + 1.15 // stands aside,
AT.bow = AT.aside + 0.75 // and bows.
AT.wipe = AT.bow + 2.9 // Then it takes the headline back,
AT.spell = AT.wipe + 0.72 // writes four letters,
AT.hop = AT.spell + 1.05 // and is the fifth.
AT.land = AT.hop + 1; AT.end = AT.land + 1.7

/** Theo stops the podcast to ask something: its film stands still at `stop` for `wait` seconds. And the tie is checked at `SLOW` of the speed it was filmed at. */
export const POD = { stop: 3.2, wait: 1.2 }, SLOW = 0.78

/** The time, and what Oubli is doing, a line at a time. */
export const LOG = [
  [0, '3:04', 'Context pieces it together.'],
  [ON.listen, '3:05', 'You just say it.'],
  [ON.people - 1.2, '3:06', 'Contacts calls Maya.'],
  [ON.text - 0.8, '3:07', 'She says yes. You approve.'],
  [ON.calendar - 1.2, '3:07', 'Calendar moves the pitch.'],
  [ON.execute - 1.2, '3:08', 'Projects has the pitch deck.'],
  [ON.documents - 1, '3:09', 'Documents has the answers.'],
  [ON.squad - 1.2, '3:10', 'Squad makes Theo a podcast.'],
  [ON.idea - 1.2, '3:14', 'Context has a better idea.'],
  [ON.build + 0.2, '3:18', 'Build makes it a game show.'],
  [ON.mom - 1.2, '3:24', 'Contacts finds Mom\u2019s remote.'],
  [ON.vibe - 1.2, '3:26', 'Vibe writes Ellie a song.'],
  [ON.discover - 1.2, '3:28', 'Discover finds dinner.'],
  [ON.tie - 0.6, '3:31', 'Oubli checks your tie, live.'],
  [ON.events - 1.2, '3:33', 'Events gets you there.'],
  [ON.drive + 0.6, '3:35', 'God\u2019s Eye View shows the way.'],
].map(([n, clock, line]) => [beat(n), clock, line]).concat([[AT.later, '6:10', 'Library keeps it all.']])

/** What you say out loud, and when each word is heard: this is what lines up with the voice. */
export const VOICE = 'Hey Oubli, call Maya and see if we can move the pitch to 5, and text me the response.'.split(' ')
const LONG = [1.2, 2.6, 1.3, 1.9, 0.9, 1, 0.8, 0.9, 1, 1.2, 0.7, 1.3, 0.8, 2.1, 1, 1.4, 0.9, 0.7, 1.8]
export const HEARD = (() => { const all = LONG.reduce((a, b) => a + b, 0); let sum = 0; return LONG.map((n) => { const t = at.voice + ((at.heard - at.voice) * sum) / all; sum += n; return t }) })()

/** What is said on a page, for a screen too small to read it on: when, by whom, what. The last ones are heard, and shown to everybody. */
export const CAPTIONS = [
  [at.asks, at.asks + 3.1, 'Oubli', 'Could the pitch move to five?', true],
  [at.says, at.ended + 0.2, 'Maya', 'Five works. Tell Alex to go.', true],
  [at.pod + 1, at.pod + 2.95, 'Eleanor', 'This whole war started over the keys to a church.', true],
  [at.pod + 3.6, at.pod + 5.35, 'Theo', 'Wait, whose keys?', true],
  [at.pod + 5.45, at.pod + 7.4, 'Eleanor', 'The Church of the Nativity, in Bethlehem.', true],
  [at.pod + 7.4, at.pod + 10.1, 'Eleanor', 'Two groups of monks both wanted the front door.', true],
  [at.camera - 0.5, at.camera + 0.6, 'You', 'How\u2019s this?'],
  [at.camera + 0.6 / SLOW, at.camera + 1.4 / SLOW, 'Oubli', 'A little to the left.'],
  [at.camera + 1.44 / SLOW, at.camera + 2.2 / SLOW, 'Oubli', 'Too far.'],
  [at.camera + 2.6 / SLOW, at.camera + 4.2 / SLOW, 'Oubli', 'There. Now go.'],
]

/** Every page the laptop opens over Home: when its section tab is pressed, which one, the page, and when it is put away. */
export const AREAS = [
  [at.people, 'people', 'maya', beat(ON.calendar - 1.2)],
  [at.calendar, 'calendar', 'empty', beat(ON.execute - 1.25)],
  [at.execute, 'execute', 'project', beat(ON.documents - 1.25)],
  [at.documents, 'documents', 'documents', beat(ON.squad - 1.25)],
  [at.squad, 'squad', 'write', beat(ON.idea - 1.25)],
  [at.build, '', 'build', beat(ON.mom - 1.25)],
  [at.mom, 'people', 'mom', beat(ON.vibe - 1.25)],
  [at.vibe, 'vibe', 'vibe', beat(ON.discover - 1.25)],
  [at.discover, 'discover', 'discover', beat(ON.tie - 0.7)],
  [at.events, 'calendar', 'event', Infinity],
]

const A = (s) => AT.answer + s
/** The conversation on the phone: how far down its strip each line is, where its words start and it ends, when it is said, and whether it is you. */
export const TALK = [
  [34, [55.6, 89.5, 112.2, 118.3, 186], -1, -1, true],
  [96.8, [24, 54, 101], A(1.3), A(1.65)],
  [137.5, [24, 46.7, 63.1, 95.2, 116.2, 130.6, 164.7, 203], A(2.05), A(2.8)],
  [178.3, [24, 64.5, 89.6, 106, 156.3, 173], A(3.25), A(3.75)],
  [243.1, [55.6, 82.9, 121.1, 145.5, 183.1, 209.6, 235.2, 244.7, 266.5, 290.5], HEARD[0], HEARD[9], true],
  [265.9, [55.6, 93.1, 115.8, 149.2, 164, 177.7, 204.2, 230.1, 252.8, 273], HEARD[9], HEARD[18], true],
  [288.6, [55.6, 118], HEARD[18], at.heard, true],
  [351.4, [24, 74.2, 115.8, 149], AT.reply + 0.15, AT.reply + 0.6],
  [412.2, [24, 66.8, 96.9, 134, 148.3, 164.7, 193], at.done, at.done + 0.8],
  [473, [24, 58.5, 95.6, 109.9, 125.1, 150.2, 202], beat(ON.card + 4), beat(ON.card + 5)],
  [533.8, [24, 73.6, 132.8, 147.1, 190], beat(ON.idea - 2), beat(ON.idea - 1)],
  [594.6, [24, 95, 109.4, 129.9, 164, 214.1, 243.5, 263.7, 314], beat(ON.game - 1), beat(ON.game + 0.6)],
  [655.4, [24, 62.4, 90.8, 116, 169], beat(ON.remote + 0.4), beat(ON.remote + 1.4)],
  [716.2, [24, 65.8, 103.1, 117.4, 162.7, 223.3, 239.6, 262, 288], beat(ON.discover + 2), beat(ON.discover + 3)],
  [777, [24, 58.5, 78.3, 92.6, 149], at.straight, at.straight + 0.5],
  [837.8, [24, 49.7, 126.8, 188.7, 223.1, 251.5, 285.7, 320], beat(ON.drive + 1.4), beat(ON.drive + 3.4)],
  [898.6, [24, 53.8, 85.7, 115], AT.later + 0.7, AT.later + 1.1],
  [939.4, [24, 68.3, 108.4, 128.9, 224], AT.later + 1.35, AT.later + 2],
]
/** Where your own words sit in a bubble of theirs: its top and its foot on the strip. */
export const BUBBLES = [[22.5, 65], [231.4, 318.6]]

/** How the voice agent is doing: when, the word at the top of its panel, and what its Matrix does. */
export const STATES = [
  [AT.answer - 1, 'thinking', 'snake'], [A(1.2), 'done', 'vu'], [A(3.8), 'idle', 'pulse'],
  [at.listen, 'listening', 'pulse'], [AT.reply, 'working', 'vu'], [AT.reply + 0.8, 'working', 'snake'],
  [at.text, 'waiting', 'pulse'], [at.approved, 'working', 'snake'], [at.done, 'done', 'vu'], [at.done + 1, 'done', 'pulse'],
  [at.type, 'listening', 'pulse'], [at.pod, 'working', 'snake'],
  [beat(ON.game - 1), 'done', 'vu'], [beat(ON.game + 0.8), 'listening', 'pulse'],
  [at.mom, 'searching', 'snake'], [at.text2, 'waiting', 'pulse'], [at.remote, 'texting', 'snake'], [beat(ON.remote + 0.4), 'done', 'vu'], [beat(ON.remote + 1.6), 'done', 'pulse'],
  [at.vibe, 'working', 'snake'], [beat(ON.discover + 2), 'done', 'vu'], [beat(ON.discover + 3.2), 'listening', 'pulse'],
  [at.straight, 'done', 'vu'], [at.straight + 0.6, 'idle', 'pulse'], [at.directions, 'searching', 'snake'], [beat(ON.drive + 1.4), 'done', 'vu'], [beat(ON.drive + 3.6), 'idle', 'pulse'],
  [AT.later + 0.7, 'done', 'vu'], [AT.evening - 0.35, 'idle', 'vu'], [AT.evening + 1, 'listening', 'pulse'],
]

/** What comes up over the phone's panel, or down over it: when, until when, what it shows from when on, and what is pressed on it when. */
export const SHEETS = [
  { on: at.text, off: at.read, note: true, shows: [[at.text, 'notice-ask'], [at.approved, 'notice-done']], press: [16, 114, 168, 162], when: at.approve },
  { on: at.game, off: at.over, shows: [[at.game, 'game-q'], [at.won, 'game-won']], press: [31.4, 264, 358.2, 317.4], when: at.tap },
  { on: at.text2, off: at.read2, shows: [[at.text2, 'drawer-mom'], [at.remote, 'drawer-mom2']], press: [16, 399, 374, 447], when: at.approve2 },
  { on: at.sheet, off: AT.later, shows: [[at.sheet, 'drawer-event'], [at.drive, 'drawer-globe']], press: [16, 461, 318, 509], when: at.directions },
]

/** The pictures of Oubli's own screens, and from when until when each is needed. The first page and the voice agent's panel stay. */
export const PICTURES = (() => {
  const shut = (name, more = 0) => beat(ON[name] + more)
  return [
    ['talk', AT.answer - 1, Infinity], ['phone-thinking', AT.answer - 1, A(1.7)], ['phone-done', A(0), Infinity], ['phone-idle', A(2), Infinity], ['home', AT.back - 0.5, Infinity],
    ['context', at.orb, shut('voice')], ['phone-listening', at.listen, Infinity], ['phone-working', AT.reply, Infinity],
    ['maya', at.people, at.calendar], ['maya2', at.ended, at.calendar], ['phone-waiting', at.text, at.read2], ['notice-ask', at.text, at.approved + 1], ['notice-done', at.approve, at.read + 1],
    ['empty', at.calendar, at.execute], ['pitch', at.calendar, at.execute], ['moved', at.slide, at.execute], ['project', at.execute, at.two], ['issue', at.card, at.documents], ['deck', at.card, at.documents],
    ['documents', at.documents, at.squad], ['write', at.squad, at.pod + 1], ['write-empty', at.squad, at.type + 1], ['pod', at.send, at.idea], ['pod-1', at.pod, at.pod + 4], ['pod-2', at.pod + 2, at.pod + 6], ['pod-3', at.pod + 3, at.pod + 8], ['pod-4', at.pod + 4, at.idea],
    ['recommends', at.idea, shut('build', 2)], ['build', at.build, at.mom], ['game-q0', at.build, at.won + 1], ['game-q1', at.build, at.won + 1], ['game-won0', at.tap, at.mom], ['game-won1', at.tap, at.mom],
    ['phone-searching', at.mom, Infinity], ['mom', at.mom, at.vibe], ['drawer-mom', at.text2, at.remote + 1], ['drawer-mom2', at.approve2, shut('read2', 2)], ['phone-texting', at.remote, at.read2], ['mom2', at.remote, at.vibe],
    ['vibe', at.vibe, at.discover], ['discover', at.discover, at.tie], ['tie', shut('tie', -0.5), at.events], ['event', at.events, AT.later], ['drawer-event', at.sheet, at.drive + 1], ['drawer-globe', at.directions, AT.later], ['drive', at.drive, AT.later],
    ['library', AT.later, AT.hero + 1.2], ['tablet', AT.later, Infinity],
  ]
})()
/** And the moving ones. */
export const CLIPS = [['pod', at.send, at.idea], ['tie', beat(ON.tie - 0.5), at.events], ['map', at.directions, AT.later], ['drive', at.directions, AT.later]]
