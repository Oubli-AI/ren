/*
 * The people in it: plain vector figures who come up from the foot of the page as they are named, and stand together once
 * before the notes come down.
 */
import { AT, LINES } from './story.js'
import { cubicIn, mix, ramp, spring } from './choreo.js'

const m = LINES.open.marks, HIGH = 700 // how tall their drawings are, the ground at the foot
/** Who comes when and goes when: the middle of them across the page, and how tall, as shares of it, on a wide page and on a tall one. */
const NAMED = [
  ['you', m.you, m.one, [0.715, 0.8], [0.3, 0.46]], ['maya', m.maya, m.one, [0.89, 0.77], [0.7, 0.44]],
  ['ellie', m.ellie, m.two, [0.8, 0.84], [0.52, 0.5]],
  ['theo', m.theo, m.three, [0.8, 0.86], [0.5, 0.5]],
  ['mom', m.mom, m.four, [0.72, 0.52], [0.3, 0.3]], ['dad', m.andAgain + 0.35, m.four, [0.88, 0.86], [0.74, 0.46]],
]
/** All of them together: on a wide page in one row, each `[middle, wide]` in their own units; on a tall one the seated ones in front. */
const WIDE = { maya: 105, you: 325, ellie: 735, sam: 1175, theo: 1480, mom: 1715, dad: 2010 }, ROW = 2190
const TALL = { maya: [200, 330], you: [455, 330], theo: [720, 330], mom: [930, 330], ellie: [290, 0], sam: [700, 0], dad: [1040, 0] }, ROWS = 1240
const ORDER = ['maya', 'you', 'theo', 'mom', 'ellie', 'sam', 'dad'] // the front row is drawn last

export function createCast(box, put) {
  const people = Object.fromEntries([...box.children].map((el) => [el.dataset.who, { el, name: el.lastElementChild, wide: el.firstElementChild.viewBox.baseVal.width }]))
  for (const who of ORDER) box.append(people[who].el)
  const stand = (who, x, high, y, size, sway, named = true) => {
    const { el } = people[who], k = high / HIGH
    put(el, 'visibility', 'inherit')
    put(el, 'transform', `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) scale(${(k * size).toFixed(4)}) rotate(${sway.toFixed(2)}deg)`)
    put(people[who].name, 'transform', `translateX(-50%) scale(${(1 / (k * size)).toFixed(4)})`)
    put(people[who].name, 'visibility', named ? 'inherit' : 'hidden')
  }
  return (t, W, H, tall) => {
    const together = t >= AT.keep, seen = new Set()
    put(box, 'visibility', t < AT.flood ? 'visible' : 'hidden')
    if (t >= AT.flood) return
    const sway = (i) => 0.7 * Math.sin(t * 1.9 + i * 2.1)
    NAMED.forEach(([who, from, to, ...at], i) => {
      if (t < from || t > to + 0.3 || together) return
      const [x, share] = at[tall ? 1 : 0], high = share * H, near = who === 'mom' ? 1 + 0.27 * spring(t - m.again, 1.5, 7) + 0.3 * spring(t - m.andAgain, 1.5, 7) : 1
      seen.add(who)
      stand(who, x * W, high, high * 1.12 * (1 - spring(t - from, 1.25, 6.5) + cubicIn(ramp(t, to, to + 0.28))) + (near - 1) * high * 0.1, near, sway(i))
    })
    if (together) ORDER.forEach((who, i) => {
      const from = AT.keep + 0.16 + 0.085 * (tall ? i : Object.keys(WIDE).indexOf(who)), [x, back] = tall ? TALL[who] : [WIDE[who], 0]
      if (t < from) return
      const k = tall ? (W * 0.94) / ROWS : Math.min((W * 0.94) / ROW, (H * 0.5) / HIGH), high = HIGH * k, edge = (W - (tall ? ROWS : ROW) * k) / 2
      seen.add(who)
      stand(who, edge + x * k, high, high * 1.12 * (1 - spring(t - from, 1.25, 6.5)) - back * k, 1, sway(i), !tall || who === 'sam')
    })
    for (const who of ORDER) if (!seen.has(who)) put(people[who].el, 'visibility', 'hidden')
  }
}
