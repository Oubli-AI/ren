/*
 * What is on the laptop at any moment, and on the tablet at the end: pictures of Oubli's own pages, slid in, opened, pressed and filled in the way they are
 * in the app. Every box is in the page's own pixels, 1120 by 700.
 */
import { S, SLOW, at, latest } from './story.js'
import { clamp, cubicInOut, mix, nod, ramp, settle, smooth } from './choreo.js'

const RAIL = 812, WIDE = 1120, OFF = [-9, -9, -8, -8] // how much of the page slides when Oubli's rail stays at the right, and when nothing does
/**
 * One page after another: when each comes in, what it is called, how much of the window it takes, which picture lies still
 * beside it while the other one carries what moves, and whether the page that moves is the one coming in.
 */
const ROOMS = [
  [-1, 'home'], [at.people, 'people', WIDE, 'context', true], [at.calendar, 'calendar', RAIL, 'maya2', true], [at.execute, 'execute', RAIL, 'moved', true],
  [at.documents, 'documents', RAIL, 'documents', false], [at.squad, 'squad', WIDE, 'documents2', true], [at.build, 'build', WIDE, 'build', false], [at.vibe, 'vibe', WIDE, 'song', false],
  [at.mom, 'mom', WIDE, 'song2', true], [at.live, 'live', WIDE, 'mom2', true], [at.go, 'event', WIDE, 'event', false], [at.route, 'route', WIDE, 'event', true],
  [S.pizza + 2, 'library'],
]
const SLIDE = 0.85
/** Where the window the Oubli mark opens is, and how far it comes up. */
const WINDOW = [480, 97.6, 1104, 628], UP = 90
/** Oubli's own dock, for whatever is pressed on it. */
const DOCK = { squad: [242.3, 655.5, 327, 689.5], vibe: [827.9, 655.5, 901.5, 689.5], mark: [1062, 650, 1106, 694] }
/** What Oubli knows, a row each, from the top. */
const ROWS = [213.6, 277.9, 342.2, 406.5, 470.8, 535.1].map((y) => [y - 3, y + 60])
/** Where each letter of what is typed into Squad ends. */
const LETTERS = [251.4, 262.8, 270.4, 277.3, 284.2, 286.8, 294.3, 301.9, 304.4, 307.4, 314.9, 318.9, 326.4, 331.3, 338.7, 346, 349.9, 352.9, 359.6, 367.2, 369.7, 377.3, 384.9, 392.5, 399.7, 407.3, 414.1, 418, 420.6, 428.1, 435.7, 438.2, 442.2, 449.7, 457.2, 459.8, 468.8, 473.7, 476.7, 488.1, 495.7, 503.2, 510.8, 513.3, 527.3, 534.1, 539, 540.6]
const LINE = [421.4, 443.1]
/** How many of them have been typed by now, and where the caret that types them stands on the page. */
const typed = (t) => Math.floor(ramp(t, at.type, at.typed) * (LETTERS.length - 1))
export const typing = (t) => ({ x: LETTERS[typed(t)] + 2, foot: LINE[1] - 2, high: 18 })

export function createScreens(stage, pictures, clips) {
  const u = stage.lid.uniforms, white = (v, box) => v.set(...(box ?? OFF))

  /** Put a page on the laptop, with whatever lies over it. A picture still on its way leaves the last one where it was. */
  function wear({ name, second, blend = 0, cover = [], soft = 14, window: cut, close, inset, film, press, pressed = 0, round = 99 }, slide) {
    if (pictures[name]) u.uPicture.value = pictures[name]
    const two = pictures[second]
    u.uSecond.value = two ?? stage.blank; u.uMix.value = two ? blend : 0; u.uSoftly.value = soft
    u.uCover.value.forEach((v, i) => white(v, two && cover[i]))
    if (cut && two) { const y = UP * (1 - cut); white(u.uCut.value, [WINDOW[0], WINDOW[1] + y, WINDOW[2], WINDOW[3] + y]); u.uCutHow.value.set(smooth(clamp(cut * 1.6)), y, 18, 0) } else u.uCutHow.value.set(0, 0, 0, 0)
    const near = close && pictures[close.name]
    u.uClose.value = near || stage.blank; white(u.uCloseAt.value, near && close.at); u.uCloseFrom.value.set(close?.from[0] ?? 0, close?.from[1] ?? 1, near ? close.on ?? 1 : 0)
    const over = inset && pictures[inset.name]
    u.uInset.value = over || stage.blank; white(u.uInsetAt.value, over && inset.at); u.uInsetFrom.value.set(...(inset?.from ?? [0, 0, 1, 1])); u.uInsetHow.value.set(inset?.corner ?? 0, over ? inset.on ?? 1 : 0)
    const moving = film && clips[film.name]
    u.uFilm.value = moving?.texture ?? stage.blank; white(u.uFilmAt.value, moving && film.at); u.uFilmHow.value.set(film?.corner ?? 0, moving ? film.on ?? 1 : 0)
    white(u.uPress.value, press); u.uPressed.value.set(pressed, round)
    const other = slide && pictures[slide.other]
    if (other) { u.uNext.value = other; u.uSlide.value.set(slide.x, slide.moves ? 1 : -1, slide.wide) } else u.uSlide.value.set(0, 0, WIDE)
  }

  /** Something lights up under the pointer, and then it is pressed. */
  const lit = (t, when) => -smooth(ramp(t, when - 0.4, when - 0.2)) * (1 - 0.5 * nod(t, when - 0.08, when + 0.12)) * (1 - ramp(t, when + 0.25, when + 0.5))
  const pushed = (t, when) => nod(t, when - 0.12, when + 0.26, 0.3)
  const fade = (t, from, long = 0.3) => smooth(ramp(t, from, from + long))
  /** A line being said, a letter's width at a time: what is left of it to hide. */
  const unsaid = (t, from, to, [x0, y0, x1, y1]) => (t >= to ? undefined : [mix(x0, x1 + 16, ramp(t, from, to)), y0, x1 + 20, y1])
  /** The game's lights run round it. */
  const bulbs = (t) => `game-q${Math.floor(t / 0.42) % 2}`

  /** What each page does while it is up. */
  const rooms = {
    home(t) {
      const up = settle((t - at.window) / 0.75)
      if (up <= 0) return { name: 'home', press: DOCK.mark, pressed: lit(t, at.mark) }
      if (up < 1) return { name: 'home', second: 'context0', window: up }
      // The newest comes in last, at the top.
      return { name: 'context', second: 'context0', soft: 60, cover: ROWS.map(([y0, y1], i) => { const x = cubicInOut(ramp(t, at.known + (5 - i) * 0.55, at.known + (5 - i) * 0.55 + 0.55)); return x < 1 ? [mix(480, 1170, x), y0, 1103, y1] : undefined }) }
    },
    people(t) {
      if (t >= at.ended + 0.3) return { name: 'maya2' }
      const his = mix(0, 1, ramp(t, at.asks, at.says - 0.4)), first = 0.87 // how much of what he says is on its first line
      const live = t < at.ended ? { name: 'wave', at: [509, 269, 656, 297], from: [(Math.floor(t * 14) % 16) / 16, 1 / 16], on: clamp((t - at.asks + 0.3) * 4) } : undefined
      return {
        name: 'maya', second: t < at.ended ? 'maya0' : 'maya2', blend: fade(t, at.ended), close: live,
        cover: t >= at.ended ? [] : [
          his < 1 ? [mix(111, 762, clamp(his / first)), 360, 770, 390] : undefined, his < 1 ? [mix(111, 200, clamp((his - first) / (1 - first))), 390, 770, 420] : undefined,
          t < at.asks ? [40, 326, 772, 392] : undefined, t < at.says ? [56, 434, 772, 494] : unsaid(t, at.says, at.says + 1.1, [104, 458, 336, 494]),
        ],
      }
    },
    calendar(t) {
      if (t >= at.moved + 0.3) return { name: 'moved', press: [559, 292.2, 802, 336.2], pressed: lit(t, at.deck), round: 12 }
      // The block is the page's own, lifted out of the hour it was in and put down an hour later.
      const y = 66 * cubicInOut(ramp(t, at.slide, at.slide + 0.7)), k = [WIDE, 700, WIDE, 700], box = [303.5, 441, 380.7, 505]
      return { name: 'empty', second: 'moved', blend: fade(t, at.moved), inset: { name: 'clash', at: [box[0], box[1] + y, box[2], box[3] + y], from: box.map((v, i) => v / k[i]), corner: 7 } }
    },
    execute(t) {
      const x = fade(t, at.issue), turn = (cubicInOut(ramp(t, at.two - 0.25, at.two + 0.35)) + cubicInOut(ramp(t, at.three - 0.25, at.three + 0.35))) / 3
      const deck = { name: 'deck', at: [52, 270, 759, 616], from: [turn, 1 / 3], on: x }
      if (x >= 1) return { name: 'issue', close: deck, press: [284.1, 226, 449.5, 258], pressed: lit(t, at.asked) }
      return { name: 'project', second: 'issue', blend: x, close: x > 0 ? deck : undefined, press: [290, 408.5, 521, 553.1], pressed: lit(t, at.pick), round: 14 }
    },
    documents: (t) => (t >= at.written + 0.3 ? { name: 'documents2' } : { name: 'documents', second: 'documents2', blend: fade(t, at.written) }),
    squad(t) {
      if (t < at.podcast) return {
        name: 'write', second: 'write0', soft: 1, cover: [t < at.typed ? [LETTERS[typed(t)] + 1, LINE[0] - 4, 868, LINE[1] + 6] : undefined, t < at.type + 0.1 ? [840, 522, 877, 560] : undefined],
        press: [842.8, 525.7, 873.8, 556.7], pressed: pushed(t, at.send), blend: 0,
      }
      const x = fade(t, at.podcast, 0.45)
      if (x < 1) return { name: 'write', second: 'podcast', blend: x, film: { name: 'hosts', at: [447.6, 239, 1097.5, 612.6], corner: 22, on: x } }
      const up = settle((t - at.idea) / 0.75)
      return {
        name: 'podcast', film: { name: 'hosts', at: [447.6, 239, 1097.5, 612.6], corner: 22 }, second: 'recommends', window: up,
        press: up > 0 ? [1007.1, 360.4, 1068.4, 394] : DOCK.mark, pressed: up > 0 ? pushed(t, at.make) : lit(t, at.ideaMark),
      }
    },
    build(t) {
      const sent = fade(t, at.sent)
      return { name: 'build', second: 'build2', blend: sent, inset: { name: bulbs(t), at: [612.9, 188, 933.7, 633], corner: 18 }, press: t < at.sent ? [291.3, 334.3, 377, 378.3] : DOCK.vibe, pressed: t < at.sent ? pushed(t, at.sendIt) : lit(t, at.vibeTab) }
    },
    // It lights up as it plays.
    vibe: (t) => (t < at.sung ? { name: 'song2', second: 'song', soft: 6, cover: [[mix(556, 1006, ramp(t, at.song, at.sung)), 317, 1006, 429]] } : { name: 'song2', press: [854, 476, 1066, 524], pressed: pushed(t, at.attach) }),
    mom(t) {
      if (t >= at.found + 0.3) return { name: 'mom2' }
      if (t >= at.sent2 + 0.3) return { name: 'mom1', second: 'mom2', blend: fade(t, at.found) }
      return { name: 'mom', second: 'mom1', blend: fade(t, at.sent2), press: [673, 382.2, 968.1, 430.2], pressed: pushed(t, at.send2) }
    },
    live: () => ({ name: 'live', film: { name: 'straight', at: [16, 97, 790, 628], corner: 20 } }),
    event: (t) => ({ name: 'event', press: [853.6, 179.2, 1080, 227.2], pressed: pushed(t, at.leave) }),
    route: (t) => ({ name: 'route', film: { name: 'way', at: [0, 81, 1120, 644], corner: 0, on: smooth(ramp(t, at.route + 0.5, at.way + 0.1)) } }),
    library: () => ({ name: 'library' }),
  }
  const dock = (t) => (t > S.squad && t < at.squad + 0.1 ? { press: DOCK.squad, pressed: lit(t, at.squadTab) } : {})

  /** The laptop's side of it. */
  function works(t) {
    const i = latest(ROOMS, t), [from, room, wide = WIDE, other, moves] = ROOMS[i], x = ramp(t, from, from + SLIDE)
    if (other && x < 1) wear(moves ? rooms[room](t) : rooms[ROOMS[i - 1][1]](t), { x: cubicInOut(x), wide, other, moves })
    else wear({ ...rooms[room](t), ...dock(t) })
  }
  /** How far the page a thing is on has slid, for what is laid over the glass from outside. */
  const slid = (name, t) => {
    const i = ROOMS.findIndex(([, room]) => room === name), enter = cubicInOut(ramp(t, ROOMS[i][0], ROOMS[i][0] + SLIDE)), leave = cubicInOut(ramp(t, ROOMS[i + 1][0], ROOMS[i + 1][0] + SLIDE))
    return leave > 0 ? { left: -0.35 * leave * WIDE, cut: (1 - leave) * WIDE, on: leave < 1, dim: 1 - 0.5 * leave } : { left: (1 - enter) * WIDE, cut: WIDE, on: enter > 0, dim: 1 }
  }

  /** Where the films inside the pages have to be by now: [which, its second, whether it runs, how fast]. */
  const running = (t) => {
    const hosts = t - at.hosts, tie = (t - at.camera) * SLOW, way = t - at.way
    return [['hosts', clamp(hosts, 0, 9.9), hosts >= 0 && hosts < 9.85, 1], ['straight', clamp(tie, 0, 3.9), tie >= 0 && tie < 3.85, SLOW], ['way', clamp(way, 0, 7.4), way >= 0 && way < 7.35, 1]]
  }
  /** The tablet has one page open, the evening's. */
  const slate = () => { if (pictures.tablet) stage.tablet.uniforms.uPicture.value = pictures.tablet }
  return { works, slate, running, slid }
}
