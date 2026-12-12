import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  cellDay, columnLetter, criticalChain, dayNumber, durationDays, durationText, GRID_TEMPLATES, cellChanges, changedWorkbook, csvRows, gridAnswer, gridAsk, gridColumns, gridDisplay, gridFromJson, gridMarkdown, gridValue, gridWorkbook,
  movedDay, nextId, normalizeGrid, personOf, pushed, readGrid, recordChanges, rowEvent, rowMatches, rowTones, rowViews, sheetCsv, sheetStats, starterGrid, tagsOf, temporalSerial, temporalText, withParts,
  type Grid, type GridBot, type GridCell, type GridColumn, type GridCondition, type GridSheet,
} from './grid.ts'

const GRID: Grid = {
  title: 'Fleet costs',
  sheets: [
    {
      name: 'Fleet',
      formats: { C: '$#,##0.00', D: '$#,##0.00' },
      rows: [
        ['Vehicle', 'Units', 'Unit cost', 'Total', 'Electric'],
        ['Van', 3, 1500, '=B2*C2', true],
        ['Truck', 1.5, 2041.67, '=B3*C3', false],
        [null, '=SUM(B2:B3)', null, '=SUM(D2:D3)'],
      ],
    },
    { name: 'Sources', rows: [['Number', 'Title', 'URL'], [1, 'Fleet report', 'https://example.com/fleet']] },
  ],
}

test('column letters', () => {
  assert.deepEqual([0, 25, 26, 27, 701, 702].map(columnLetter), ['A', 'Z', 'AA', 'AB', 'ZZ', 'AAA'])
})

test('a grid is normalized to named sheets of plain cells, as the server does', () => {
  const grid = normalizeGrid({
    title: '  Costs  ',
    sheets: [
      { name: 'Costs', rows: [['a', 1, 2.5, true, null], 'not a row', [Number.NaN, { x: 1 }, [1]]], formats: { B: '#,##0', b: '0', C: '', D: 3 } },
      'not a sheet',
      { name: 'costs', rows: [] },
      { name: ' Q1: plan / [draft]  and a name that is far too long for Excel ' },
      { rows: [[1]] },
    ],
  })
  assert.equal(grid?.title, 'Costs')
  assert.deepEqual(grid?.sheets.map((sheet) => sheet.name), ['Costs', 'Sheet2', 'Q1 plan draft and a name that i', 'Sheet4'])
  assert.deepEqual(grid?.sheets[0], { name: 'Costs', rows: [['a', 1, 2.5, true, null], [null, null, null]], formats: { B: '#,##0' } })
  assert.deepEqual(normalizeGrid(grid), grid)
  assert.deepEqual(normalizeGrid({ sheets: [{ name: 'sheet2' }, {}] })?.sheets.map((sheet) => sheet.name), ['sheet2', 'Sheet3'])
  assert.equal(normalizeGrid({ title: 'x', sheets: [] }), null)
  assert.equal(normalizeGrid([1]), null)
  assert.deepEqual(normalizeGrid({ sheets: [{ rows: [] }] }), { title: 'Spreadsheet', sheets: [{ name: 'Sheet1', rows: [] }] })
  assert.deepEqual(normalizeGrid(starterGrid()), starterGrid())
})

test('a grid reads as a fence with a row a line and parses back', () => {
  const fence = gridMarkdown(GRID)
  assert.ok(fence.startsWith('```grid\n{"title": "Fleet costs", "sheets": [\n    {"name": "Fleet", "formats": {'))
  assert.ok(fence.includes('\n      ["Van",3,1500,"=B2*C2",true],\n'))
  assert.deepEqual(gridFromJson(fence.slice('```grid\n'.length, -'\n```'.length)), GRID)
  assert.equal(gridFromJson('{not json'), null)
  assert.equal(gridFromJson('3'), null)
})

test('before a spreadsheet calculates it, a grid shows each cell as written', () => {
  assert.deepEqual(gridDisplay(GRID)[0]?.rows, [
    ['Vehicle', 'Units', 'Unit cost', 'Total', 'Electric'],
    ['Van', '3', '1500', '=B2*C2', 'TRUE'],
    ['Truck', '1.5', '2041.67', '=B3*C3', 'FALSE'],
    ['', '=SUM(B2:B3)', '', '=SUM(D2:D3)', ''],
  ])
})

test('a grid opens as a workbook: formulas, a bold, tinted, frozen header, column formats on the data cells', () => {
  const workbook = gridWorkbook(GRID)
  assert.deepEqual(workbook.sheetOrder, ['sheet-1', 'sheet-2'])
  const fleet = workbook.sheets?.['sheet-1']
  assert.equal(fleet?.name, 'Fleet')
  assert.deepEqual(fleet?.freeze, { xSplit: 0, ySplit: 1, startRow: 1, startColumn: -1 })
  assert.deepEqual(fleet?.cellData?.[0]?.[2], { v: 'Unit cost', s: 'header' })
  assert.deepEqual(fleet?.cellData?.[1]?.[2], { v: 1500, s: 'format-$#,##0.00' })
  assert.deepEqual(fleet?.cellData?.[1]?.[3], { f: '=B2*C2', s: 'format-$#,##0.00' })
  assert.deepEqual(fleet?.cellData?.[1]?.[4], { v: true })
  assert.equal(fleet?.cellData?.[3]?.[0], undefined)
  assert.deepEqual(workbook.styles, { header: { bl: 1, bg: { rgb: '#F3F3F7' } }, 'format-$#,##0.00': { n: { pattern: '$#,##0.00' } } })
  assert.deepEqual(fleet?.defaultStyle, { ff: 'Inter Variable', fs: 10, vt: 2 })
  assert.equal(fleet?.rowCount, 54)
  assert.equal(fleet?.columnCount, 11)
  // A column is as wide as its longest text: a formula's text before a spreadsheet has calculated it, its result after.
  assert.equal(fleet?.columnData?.[3]?.w, 120)
  const shown = gridDisplay(GRID).map((sheet) => ({ ...sheet, rows: sheet.rows.map((row) => row.map((cell) => (cell.startsWith('=') ? '$7,562.51' : cell))) }))
  assert.equal(gridWorkbook(GRID, shown).sheets?.['sheet-1']?.columnData?.[3]?.w, 104)
})

test('what the spreadsheet reads back becomes the grid, its formulas\' results and what it shows', () => {
  const money = '$#,##0.00'
  const read = readGrid('Fleet costs', [{
    name: 'Fleet',
    formulas: [['', '', '', '', ''], ['', '', '', '=B2*C2', ''], ['', '', '', '=B3*C3', ''], ['', '=SUM(B2:B3)', '', '=SUM(D2:D3)', ''], ['', '', '', '', '']],
    values: [['Vehicle', 'Units', 'Unit cost', 'Total', ''], ['Van', 3, 1500, 4500, undefined], ['Truck', 1.5, 2041.67, 3062.505, null], ['', 4.5, null, 7562.505, null], [null, null, null, null, null]],
    formats: [['', '', '', '', ''], ['', '', money, money, ''], ['', '', money, money, ''], ['', '', '', money, ''], ['', '', '', '', '']],
    display: [['Vehicle', 'Units', 'Unit cost', 'Total', ''], ['Van', '3', '$1,500.00', '$4,500.00', ''], ['Truck', '1.5', '$2,041.67', '$3,062.51', ''], ['', '4.5', '', '$7,562.51', ''], ['', '', '', '', '']],
  }])
  assert.deepEqual(read.grid, {
    title: 'Fleet costs',
    sheets: [{
      name: 'Fleet',
      rows: [['Vehicle', 'Units', 'Unit cost', 'Total'], ['Van', 3, 1500, '=B2*C2'], ['Truck', 1.5, 2041.67, '=B3*C3'], [null, '=SUM(B2:B3)', null, '=SUM(D2:D3)']],
      formats: { C: money, D: money },
    }],
  })
  assert.deepEqual(read.values, [[['Vehicle', 'Units', 'Unit cost', 'Total'], ['Van', 3, 1500, 4500], ['Truck', 1.5, 2041.67, 3062.505], ['', 4.5, null, 7562.505]]])
  assert.deepEqual(read.display[0]?.rows[3], ['', '4.5', '', '$7,562.51'])
  assert.deepEqual(normalizeGrid(read.grid), read.grid)
  const empty = readGrid('  ', [{ name: 'Sheet1', formulas: [['']], values: [[null]], formats: [['']], display: [['']] }])
  assert.deepEqual(empty.grid, { title: 'Spreadsheet', sheets: [{ name: 'Sheet1', rows: [] }] })
})

test('a block holds a grid, and what it shows and its workbook only as a spreadsheet wrote them', () => {
  const display = gridDisplay(GRID)
  const workbook = { id: 'grid', sheetOrder: ['sheet-1'], sheets: { 'sheet-1': {} } }
  assert.deepEqual(gridValue(GRID, display, workbook), { grid: GRID, display, workbook })
  assert.deepEqual(gridValue(GRID, null, null), { grid: GRID, display: null, workbook: null })
  // What it shows is for other sheets, or isn't sheets of text; the workbook isn't one.
  assert.deepEqual(gridValue(GRID, display.slice(1), { sheets: [] }), { grid: GRID, display: null, workbook: null })
  assert.deepEqual(gridValue(GRID, [{ name: 'Fleet', rows: [[1]] }, { name: 'Sources', rows: [] }], 'workbook'), { grid: GRID, display: null, workbook: null })
  assert.equal(gridValue({ sheets: [] }, display, workbook), null)
  assert.equal(gridValue(null, null, null), null)
})

test('a sheet as CSV quotes what needs it', () => {
  assert.equal(sheetCsv([['Name', 'Note'], ['Van, long', 'said "ok"'], ['Truck', 'line\nbreak']]), 'Name,Note\r\n"Van, long","said ""ok"""\r\nTruck,"line\nbreak"')
})

test('a sheet\'s columns are typed from its header and its cells, as AppSheet reads a sheet', () => {
  const sheet: GridSheet = {
    name: 'Leads',
    formats: { C: '$#,##0.00', D: '0.0%', E: 'yyyy-mm-dd', K: 'h:mm' },
    rows: [
      ['Name', 'Units', 'Price', 'Share', 'Due', 'Email', 'Phone', 'Site', 'Photo', 'Office address', 'Opens', 'Won', 'Stage', 'Notes', 'Total', 'Mixed', null],
      ['Acme', 3, 1500, 0.25, 46347, 'ann@acme.com', '+1 415 555 0100', 'https://acme.com', 'https://acme.com/logo.png', '1 Main St, Springfield', 0.375, true, 'New', 'Met at the fair.', '=B2*C2', 1],
      ['Bolt', 1, 20.5, 0.5, 46348, 'bo@bolt.io', '(415) 555-0101', 'https://bolt.io/about', 'https://bolt.io/a.JPG?x=1', '2 Oak Ave', 0.5, false, 'Won', 'A first line\nand a second', '=B3*C3', 'one'],
      ['Core', 2, 9, 0.1, null, 'c@core.dev', '+44 20 7946 0958', 'http://core.dev', 'https://core.dev/c.webp', '3 Elm Rd', 0.75, true, 'New', '', '=B4*C4', null],
    ],
  }
  const values = sheet.rows.map((row, r) => row.map((cell, c) => (r > 0 && c === 14 ? [4500, 20.5, 18][r - 1] ?? null : cell)))
  const columns = gridColumns(sheet, values)
  assert.deepEqual(columns.map((column) => column.type), [
    'text', 'number', 'price', 'percent', 'date', 'email', 'phone', 'url', 'image', 'address', 'time', 'yesno', 'enum', 'longtext', 'number', 'text', 'text',
  ])
  assert.deepEqual(columns[12], { name: 'Stage', type: 'enum', options: ['New', 'Won'] })
  // A column without a header goes by its letter.
  assert.equal(columns[16]?.name, 'Q')
  // Before a spreadsheet has calculated it, a column of formulas has no values to type it by.
  assert.equal(gridColumns(sheet)[14]?.type, 'text')
  assert.deepEqual(gridColumns({ name: 'Empty', rows: [] }), [])
})

test('dates, times and places written as text are typed too, and a number\'s format tells money from a date', () => {
  const typed = (cells: (string | number)[], format?: string) =>
    gridColumns({ name: 'S', rows: [['Column'], ...cells.map((cell) => [cell])], ...(format ? { formats: { A: format } } : {}) })[0]?.type
  assert.equal(typed(['2026-11-21', '2026-12-01']), 'date')
  assert.equal(typed(['2026-11-21 09:30', '2026-12-01T18:00:05']), 'datetime')
  assert.equal(typed(['9:30', '18:00']), 'time')
  assert.equal(typed(['37.7749, -122.4194', '-33.86,151.21']), 'latlong')
  assert.equal(typed(['Open', 'Open', 'Closed', 'Open']), 'enum')
  assert.equal(typed(['A-1', 'A-2', 'A-3']), 'text')
  assert.equal(typed([46347], '[$-409]d-mmm-yy'), 'date')
  assert.equal(typed([46347.5], 'yyyy-mm-dd hh:mm'), 'datetime')
  assert.equal(typed([12], '#,##0.00 [$€-407]'), 'price')
  assert.equal(typed([12], '#,##0 "days"'), 'number')
})

test('a date and a time go between an input\'s text and the number a spreadsheet keeps', () => {
  assert.equal(temporalSerial('date', '2026-11-21'), 46347)
  assert.equal(temporalText('date', 46347), '2026-11-21')
  assert.equal(temporalSerial('time', '09:00'), 0.375)
  assert.equal(temporalText('time', 0.375), '09:00')
  assert.equal(temporalText('time', 46347.75), '18:00')
  const moment = temporalSerial('datetime', '2026-11-21T09:30') ?? 0
  assert.ok(Math.abs(moment - (46347 + 9.5 / 24)) < 1e-9)
  assert.equal(temporalText('datetime', moment), '2026-11-21T09:30')
  assert.equal(temporalSerial('datetime', '2026-11-21 09:30'), moment)
  assert.equal(temporalSerial('date', 'soon'), null)
})

test('a date cell falls on a day, whether a spreadsheet keeps it as a number or as text', () => {
  assert.equal(cellDay(46347), '2026-11-21')
  assert.equal(cellDay(46347.75), '2026-11-21')
  assert.equal(cellDay('2026-11-21'), '2026-11-21')
  assert.equal(cellDay('2026-11-21 09:30'), '2026-11-21')
  assert.equal(cellDay('soon'), null)
  assert.equal(cellDay(true), null)
  assert.equal(cellDay(null), null)
  assert.equal(cellDay(1e20), null)
})

test('a sheet gets a view for each kind of data it holds, and a dashboard of two or more', () => {
  const columns = (...types: GridColumn['type'][]): GridColumn[] => types.map((type) => ({ name: type, type, options: [] }))
  assert.deepEqual(rowViews(columns('text', 'email', 'phone')), ['cards'])
  assert.deepEqual(rowViews(columns('text', 'price')), ['cards', 'chart'])
  assert.deepEqual(rowViews(columns('text', 'enum', 'date', 'address', 'image')), ['cards', 'board', 'chart', 'calendar', 'map', 'gallery', 'dashboard'])
  assert.deepEqual(rowViews(columns('text', 'status')), ['cards', 'board', 'chart'])
  assert.deepEqual(rowViews(columns('text', 'date', 'datetime', 'person')), ['cards', 'timeline', 'workload', 'calendar', 'dashboard'])
  assert.deepEqual(rowViews(columns('text', 'latlong', 'datetime')), ['cards', 'calendar', 'map', 'dashboard'])
  assert.deepEqual(rowViews(columns('time', 'yesno', 'url', 'longtext')), ['cards'])
})

test('a sheet keeps its slices and rules, each test and color checked, and its fence writes them back', () => {
  const grid = normalizeGrid({ title: 'Plans', sheets: [{
    name: 'Plans',
    rows: [['Name', 'Kind'], ['Delta Center', 'Show']],
    slices: [
      { name: ' Shows ', where: [{ column: 'Kind', op: '=', value: 'Show' }, { column: 'Kind', op: 'like', value: 'x' }, { op: '=' }] },
      { name: 'shows', where: [] }, { name: '' }, 'not a slice', { name: 'Everything' },
    ],
    rules: [
      { where: [{ column: 'Cost', op: '>', value: 50 }], columns: ['Cost', 3, ''], color: 'red', bold: true },
      { where: [{ column: 'Kind', op: 'filled', value: null }], color: 'teal' },
      { color: 'gray', bold: 'yes' },
    ],
  }] })
  const sheet = grid?.sheets[0]
  assert.deepEqual(sheet?.slices, [{ name: 'Shows', where: [{ column: 'Kind', op: '=', value: 'Show' }] }, { name: 'Everything', where: [] }])
  assert.deepEqual(sheet?.rules, [
    { where: [{ column: 'Cost', op: '>', value: 50 }], columns: ['Cost'], color: 'red', bold: true },
    { where: [], columns: [], color: 'gray' },
  ])
  assert.ok(grid)
  assert.deepEqual(gridFromJson(gridMarkdown(grid).replace(/^```grid\n|\n```$/g, '')), grid)
  assert.deepEqual(normalizeGrid({ sheets: [{ name: 'Bare', rows: [], slices: [], rules: 'none' }] })?.sheets[0], { name: 'Bare', rows: [] })
})

test('a column is the type a person chose for it, kept with the sheet, and a sheet stays locked', () => {
  const grid = gridFromJson(JSON.stringify({ sheets: [{
    name: 'Tasks', rows: [['Task', 'Stage'], ['Write', 'To do'], ['Film', 'Doing'], ['Ship', 'Done']], locked: true,
    fields: { Stage: { type: 'enum' }, Task: { type: 'poem' }, Gone: 'enum' },
  }] }))
  const [sheet] = grid?.sheets ?? []
  assert.deepEqual(sheet?.fields, { Stage: { type: 'enum' } })
  assert.equal(sheet?.locked, true)
  assert.deepEqual(sheet && gridColumns(sheet)[1], { name: 'Stage', type: 'enum', options: ['To do', 'Doing', 'Done'] })
  assert.match(grid ? gridMarkdown(grid) : '', /"fields": \{"Stage":\{"type":"enum"\}\}, "locked": true, "rows"/)
  assert.deepEqual(grid && gridFromJson(gridMarkdown(grid).slice(8, -4)), grid)
})

test('a sheet\'s key numbers: totals, averages, how many are done and how many are overdue', () => {
  const sheet: GridSheet = { name: 'Tasks', formats: { B: '$#,##0', C: '0%' }, rows: [
    ['Task', 'Budget', 'Progress', 'Done', 'Due'], ['Write', 1200, 0.5, true, '2026-11-01'], ['Film', 8100, 0.25, false, '2026-11-02'], ['Ship', null, null, false, '2026-12-24'],
  ] }
  const value = (row: number, column: number) => sheet.rows[row]?.[column]
  assert.deepEqual(sheetStats(sheet, gridColumns(sheet), [1, 2, 3], value, '2026-12-12'), [
    { label: 'Total Budget', value: '$9.3K' }, { label: 'Average Progress', value: '38%' }, { label: 'Done', value: '1 of 3' }, { label: 'Overdue', value: '1' },
  ])
  assert.deepEqual(sheetStats(sheet, gridColumns(sheet), [3], value, '2026-12-12'), [{ label: 'Done', value: '0 of 1' }, { label: 'Overdue', value: '0' }])
})

test('a sheet read back from the spreadsheet keeps its slices, rules and bots, found by its name', () => {
  const bots: GridBot[] = [{ name: 'New plan', ask: 'Find tickets for it.', on: 'added' }]
  const from: Grid = { title: 'Plans', sheets: [
    { name: 'Plans', rows: [['Name']], slices: [{ name: 'All', where: [] }], rules: [{ where: [], columns: [], color: 'blue' }], bots },
    { name: 'Notes', rows: [['Note']] },
  ] }
  const read: Grid = { title: 'Plans', sheets: [{ name: 'Notes', rows: [['Note'], ['Bring tickets']] }, { name: 'Plans', rows: [['Name'], ['Ballet West']] }] }
  assert.deepEqual(withParts(read, from).sheets, [
    { name: 'Notes', rows: [['Note'], ['Bring tickets']] },
    { name: 'Plans', rows: [['Name'], ['Ballet West']], slices: [{ name: 'All', where: [] }], rules: [{ where: [], columns: [], color: 'blue' }], bots },
  ])
})

test('a sheet keeps bots with an event or a schedule, a schedule filled out as a new one is, as the server does', () => {
  const grid = normalizeGrid({ title: 't', sheets: [{ name: 'S', rows: [['A']], bots: [
    { name: ' Adds ', on: 'added', ask: ' go ', slice: 'Hot' },
    { name: 'adds', on: 'changed', ask: 'same name' },
    { name: 'No ask', on: 'added', ask: ' ' },
    { name: 'Bad event', on: 'deleted', ask: 'go' },
    { name: 'Daily', schedule: { every: 'day', time: '07:30', cron: '*' }, ask: 'go' },
    { name: 'Bad schedule', schedule: { every: 'month' }, ask: 'go' },
  ] }] })
  assert.deepEqual(grid?.sheets[0]?.bots, [
    { name: 'Adds', ask: 'go', on: 'added', slice: 'Hot' },
    { name: 'Daily', ask: 'go', schedule: { every: 'day', hours: 24, time: '07:30', weekday: 0, timezone: 'UTC' } },
  ])
  assert.ok(grid)
  assert.deepEqual(gridFromJson(gridMarkdown(grid).replace(/^```grid\n|\n```$/g, '')), grid)
})

test('a row passes a test on a cell by the column\'s type: dates by their day, numbers as numbers, text without case or accents', () => {
  const columns: GridColumn[] = [
    { name: 'Name', type: 'text', options: [] }, { name: 'Kind', type: 'enum', options: ['Show', 'Park'] },
    { name: 'Cost', type: 'number', options: [] }, { name: 'Date', type: 'date', options: [] }, { name: 'Open', type: 'yesno', options: [] },
  ]
  // Ballet West: a show on 2026-12-05 (a spreadsheet's day number) for 60, open; the cost of a row after it is empty.
  const ballet: GridCell[] = ['Café Ballet West', 'Show', 60, 46361, true]
  const shown = ['Café Ballet West', 'Show', '60', '2026-12-05', 'TRUE']
  const passes = (where: GridCondition[], row = ballet) => rowMatches(where, columns, (c) => row[c], (c) => (row === ballet ? shown[c] ?? '' : String(row[c] ?? '')))
  assert.equal(passes([{ column: 'kind', op: '=', value: 'show' }]), true)
  assert.equal(passes([{ column: 'Name', op: 'contains', value: 'cafe ballet' }]), true)
  assert.equal(passes([{ column: 'Cost', op: '>', value: 50 }, { column: 'Cost', op: '<=', value: '60' }]), true)
  assert.equal(passes([{ column: 'Cost', op: '<', value: 60 }]), false)
  assert.equal(passes([{ column: 'Date', op: '>=', value: '2026-12-05' }, { column: 'Date', op: '<', value: '2026-12-06' }]), true)
  assert.equal(passes([{ column: 'Date', op: '=', value: 46361.5 }]), true)
  assert.equal(passes([{ column: 'Open', op: '=', value: 'Yes' }]), true)
  assert.equal(passes([{ column: 'Open', op: '!=', value: true }]), false)
  assert.equal(passes([{ column: 'Missing', op: 'filled' }]), false)
  assert.equal(passes([]), true)
  const later: GridCell[] = ['Liberty Park', 'Park', null, '2026-11-25', false]
  assert.equal(passes([{ column: 'Cost', op: 'empty' }], later), true)
  assert.equal(passes([{ column: 'Cost', op: '<', value: 100 }], later), false)
  assert.equal(passes([{ column: 'Cost', op: '!=', value: 100 }], later), true)
  assert.equal(passes([{ column: 'Date', op: '<', value: '2026-12-01' }], later), true)
})

test('a row\'s cells take the color of the last rule the row passes that formats their column, and bold from any', () => {
  const columns: GridColumn[] = [{ name: 'Name', type: 'text', options: [] }, { name: 'Cost', type: 'number', options: [] }]
  const row: GridCell[] = ['Delta Center', 85]
  const tones = rowTones([
    { where: [{ column: 'Cost', op: '>', value: 50 }], columns: [], color: 'yellow', bold: true },
    { where: [{ column: 'Cost', op: '>', value: 80 }], columns: ['cost'], color: 'red' },
    { where: [{ column: 'Cost', op: '>', value: 100 }], columns: [], color: 'gray' },
  ], columns, (c) => row[c], (c) => String(row[c] ?? ''))
  assert.deepEqual(tones, [{ color: 'yellow', bold: true }, { color: 'red', bold: true }])
})

test('a column links to another sheet\'s rows, is asked for under tests, and a sheet keeps its buttons', () => {
  const grid = normalizeGrid({ title: 'Work', sheets: [
    {
      name: 'Tasks', rows: [['Task', 'Client', 'Tags', 'Why'], ['Write', 'Acme', 'a, b', null], ['Film', 'Globex', 'b', null]],
      fields: { Client: { type: 'ref', sheet: 'Clients' }, Tags: { type: 'tags', sheet: 'Clients' }, Why: { when: [{ column: 'Task', op: '=', value: 'Film' }, { op: 'is' }] } },
      actions: [
        { name: 'Done', set: { Task: 'Done', Count: { no: 1 } }, to: 'Archive', move: true, link: ' https://example.com/{Task} ', ask: 'Check {Task}.' },
        { name: 'Copy', to: 'Archive', move: 'yes' }, { name: 'Nothing' }, { set: { Task: 'x' } },
      ],
    },
    { name: 'Clients', rows: [['Name'], ['Acme'], ['Globex']] },
  ] })
  const sheet = grid?.sheets[0]
  assert.deepEqual(sheet?.fields, { Client: { type: 'ref', sheet: 'Clients' }, Tags: { type: 'tags' }, Why: { when: [{ column: 'Task', op: '=', value: 'Film' }] } })
  assert.deepEqual(sheet?.actions, [
    { name: 'Done', set: { Task: 'Done', Count: null }, to: 'Archive', move: true, link: 'https://example.com/{Task}', ask: 'Check {Task}.' },
    { name: 'Copy', to: 'Archive' },
  ])
  const columns = sheet ? gridColumns(sheet, undefined, grid?.sheets) : []
  assert.deepEqual(columns.map((column) => [column.type, column.options]), [['text', []], ['ref', ['Acme', 'Globex']], ['tags', ['a', 'b']], ['text', []]])
  assert.deepEqual(gridFromJson(grid ? gridMarkdown(grid).split('\n').slice(1, -1).join('\n') : ''), grid)
})

test('tags, a person, a duration and the next ID read and write as their cells keep them', () => {
  assert.deepEqual(tagsOf(' event,urgent , '), ['event', 'urgent'])
  assert.deepEqual(personOf('Ana Ruiz <ana@example.com>'), { name: 'Ana Ruiz', contact: 'ana@example.com' })
  assert.deepEqual(personOf('<+18015550100>'), { name: '+18015550100', contact: '+18015550100' })
  assert.deepEqual(personOf('Cy Diaz'), { name: 'Cy Diaz', contact: '' })
  assert.equal(durationText(1.5), '36:00')
  assert.equal(durationDays('1:30'), 0.0625)
  assert.equal(durationDays('2'), 2 / 24)
  assert.equal(durationDays('soon'), null)
  assert.equal(nextId(['INV-0007', null, 'note']), 'INV-0008')
  assert.equal(nextId(['T-99']), 'T-100')
  assert.equal(nextId([41]), '42')
  assert.equal(nextId([]), '1')
})

test('a sheet\'s key numbers count flags, average ratings and total durations', () => {
  const sheet: GridSheet = {
    name: 'Tasks', rows: [['Task', 'Urgent', 'Score', 'Time'], ['Write', true, 4, 0.0625], ['Film', false, 5, 1.5]],
    fields: { Urgent: { type: 'flag' }, Score: { type: 'rating' }, Time: { type: 'duration' } },
  }
  assert.deepEqual(sheetStats(sheet, gridColumns(sheet), [1, 2], (r, c) => sheet.rows[r]?.[c], '2026-11-21'), [
    { label: 'Urgent', value: '1 of 2' }, { label: 'Average Score', value: '4.5 of 5' }, { label: 'Total Time', value: '37:30' },
  ])
})

test('a sheet keeps its group, its charts and a report slice, and a row names its parent and the row it starts after', () => {
  const grid = normalizeGrid({ sheets: [{
    name: 'Plan', rows: [['Task', 'Stage', 'After', 'Parent'], ['Launch', 'Doing', null, null], ['Book venue', 'Done', null, 'Launch'], ['Print flyers', 'To do', 'Book venue', 'Launch']],
    fields: { Stage: { type: 'enum' }, After: { type: 'after' }, Parent: { type: 'parent' } },
    slices: [{ name: 'Open', where: [{ column: 'Stage', op: '!=', value: 'Done' }], all: true }, { name: 'Mine', where: [], all: 'yes' }],
    group: ' Stage ', charts: [{ kind: 'pie', by: 'Stage' }, { kind: 'line', by: 'Stage', of: 'Cost' }, { kind: 'radar', by: 'Stage' }, { kind: 'bar' }],
  }] })
  const [sheet] = grid?.sheets ?? []
  assert.deepEqual(sheet?.slices, [{ name: 'Open', where: [{ column: 'Stage', op: '!=', value: 'Done' }], all: true }, { name: 'Mine', where: [] }])
  assert.equal(sheet?.group, 'Stage')
  assert.deepEqual(sheet?.charts, [{ kind: 'pie', by: 'Stage' }, { kind: 'line', by: 'Stage', of: 'Cost' }])
  const rows = ['Launch', 'Book venue', 'Print flyers']
  assert.deepEqual(sheet && gridColumns(sheet).slice(2), [{ name: 'After', type: 'after', options: rows }, { name: 'Parent', type: 'parent', options: rows }])
  assert.deepEqual(grid && gridFromJson(gridMarkdown(grid).slice(8, -4)), grid)
})

test('a date is tested against a day counted from today', () => {
  const columns: GridColumn[] = [{ name: 'Due', type: 'date', options: [] }]
  const day = (days: number) => new Date(Date.now() + days * 86_400_000).toLocaleDateString('en-CA')
  const passes = (due: string, where: GridCondition[]) => rowMatches(where, columns, () => due, () => due)
  assert.ok(passes(day(0), [{ column: 'Due', op: '=', value: 'today' }]))
  assert.ok(passes(day(3), [{ column: 'Due', op: '<', value: 'today+7' }, { column: 'Due', op: '>', value: 'Today' }]))
  assert.ok(!passes(day(-40), [{ column: 'Due', op: '>=', value: 'today-30' }]))
})

test('a moved task pushes the ones that start after it, and the last chain sets the finish', () => {
  assert.equal(dayNumber('2026-12-07'), 20794)
  assert.equal(dayNumber('soon'), null)
  assert.equal(movedDay('2026-12-30', 3), '2027-01-02')
  assert.equal(movedDay('2026-12-07T09:30', -1), '2026-12-06T09:30')
  assert.equal(movedDay(46361, 2), 46363)
  assert.equal(movedDay('soon', 2), 'soon')
  const tasks = [
    { name: 'Launch', start: 0, end: 30, after: '' }, { name: 'Book', start: 3, end: 6, after: '' }, { name: 'Print', start: 4, end: 8, after: 'Book' },
    { name: 'Invite', start: 20, end: 21, after: 'Print' }, { name: 'Loop', start: 1, end: 1, after: 'Loop' }, { name: 'Notes', start: 9, end: 10, after: '' },
  ]
  assert.deepEqual(pushed(tasks).map((task) => [task.start, task.end]), [[0, 30], [3, 6], [7, 11], [20, 21], [1, 1], [9, 10]])
  assert.deepEqual(criticalChain(tasks).map((task) => task.name), ['Invite', 'Print', 'Book'])
  assert.deepEqual(criticalChain(tasks.slice(0, 2)), [])
})

test('an ask made in the open spreadsheet names its sheet, and a spreadsheet in the answer is read apart from its words', () => {
  assert.match(gridAsk('  Track my job applications ', 'Plan'), /^Track my job applications\n\nThis was asked inside the open spreadsheet attached to this message, with its sheet "Plan" in view\./)
  const grid: Grid = { title: 'Jobs', sheets: [{ name: 'Jobs', group: 'Stage', charts: [{ kind: 'pie', by: 'Stage' }], actions: [{ name: 'Applied', set: { Stage: 'Applied' } }],
    bots: [{ name: 'Follow up', ask: 'Draft a follow-up.', on: 'changed' }], rows: [['Company', 'Stage'], ['Acme', 'Applied']] }] }
  assert.deepEqual(gridAnswer(`Here it is.\n\n${gridMarkdown(grid)}\n\nI added a Stage column.`), { grid, words: 'Here it is.\n\n\n\nI added a Stage column.' })
  assert.deepEqual(gridAnswer('Three deals close this month: 12,400 in all.'), { grid: null, words: 'Three deals close this month: 12,400 in all.' })
  assert.deepEqual(gridAnswer('```grid\nnot a sheet\n```'), { grid: null, words: '```grid\nnot a sheet\n```' })
})

test('a ready sheet is a sheet as the fence keeps one, with a view of its own to open in', () => {
  for (const { sheet } of GRID_TEMPLATES) {
    assert.deepEqual(normalizeGrid({ title: sheet.name, sheets: [sheet] }), { title: sheet.name, sheets: [sheet] })
    const headers = sheet.rows[0] ?? []
    for (const name of [...Object.keys(sheet.fields ?? {}), ...(sheet.group ? [sheet.group] : []), ...(sheet.charts ?? []).flatMap((chart) => [chart.by, ...(chart.of ? [chart.of] : [])]),
      ...(sheet.slices ?? []).flatMap((slice) => slice.where.map((test) => test.column)), ...(sheet.actions ?? []).flatMap((action) => Object.keys(action.set ?? {}))]) {
      assert.ok(headers.includes(name), `${sheet.name} has no column ${name}`)
    }
  }
})

test('a CSV file reads as rows, quoted cells whole and numbers as numbers', () => {
  assert.deepEqual(csvRows('\uFEFFName,Amount,Zip,Paid\r\n"Ruiz, Ana",12.50,01234,TRUE\n"She said ""hi""\nthen left",-3,,false\n\n'),
    [['Name', 'Amount', 'Zip', 'Paid'], ['Ruiz, Ana', 12.5, '01234', true], ['She said "hi"\nthen left', -3, null, false]])
  assert.deepEqual(csvRows('Name\tCity\nAna\tSalt Lake City, UT'), [['Name', 'City'], ['Ana', 'Salt Lake City, UT']])
  assert.deepEqual(csvRows(''), [])
})

test('a row is a calendar event all day from its first day to its last', () => {
  const event = rowEvent('Launch; party', 'Stage: Doing\nOwner: Ana, Ben', '2026-12-30', '2027-01-02').split('\r\n')
  assert.deepEqual([event[0], event.at(-1)], ['BEGIN:VCALENDAR', 'END:VCALENDAR'])
  assert.ok(event.includes('DTSTART;VALUE=DATE:20261230') && event.includes('DTEND;VALUE=DATE:20270103'))
  assert.ok(event.includes('SUMMARY:Launch\\; party') && event.includes('DESCRIPTION:Stage: Doing\\nOwner: Ana\\, Ben'))
  assert.ok(rowEvent('One day', '', '2026-12-30').includes('DTEND;VALUE=DATE:20261231'))
})

test('a spreadsheet that takes an open one\'s place keeps the sheets it left alone and the ids of the ones it changed', () => {
  const was: Grid = { title: 'Plan', sheets: [{ name: 'Tasks', rows: [['Task'], ['Book']] }, { name: 'Notes', rows: [['Note'], ['Call Ana']] }] }
  const raw = { id: 'grid', name: 'Plan', styles: { mine: { bl: 1 } }, sheetOrder: ['sheet-1', 'sheet-2'], resources: [{ name: 'COMMENTS', data: '{}' }],
    sheets: { 'sheet-1': { id: 'sheet-1', name: 'Tasks', cellData: { 0: { 0: { v: 'Task', s: 'mine' } } } }, 'sheet-2': { id: 'sheet-2', name: 'Notes', cellData: { 5: { 5: { v: 'kept' } } } } } }
  const held = gridValue(was, null, raw)?.workbook
  assert.ok(held)
  const next: Grid = { title: 'Plan B', sheets: [{ name: 'New', rows: [['A']] }, { name: 'Notes', rows: [['Note'], ['Call Ana']] }, { name: 'Tasks', rows: [['Task', 'Done'], ['Book', true]] }] }
  const workbook = changedWorkbook(next, was, held)
  assert.equal(workbook.name, 'Plan B')
  assert.deepEqual(workbook.sheetOrder, ['sheet-3', 'sheet-2', 'sheet-1'])
  assert.equal(workbook.sheets['sheet-2'], raw.sheets['sheet-2'])
  assert.deepEqual([workbook.sheets['sheet-1']?.name, workbook.sheets['sheet-1']?.cellData?.[1]?.[1]?.v, workbook.sheets['sheet-3']?.name], ['Tasks', true, 'New'])
  assert.deepEqual([Object.keys(workbook.styles ?? {}).sort(), workbook.resources], [['header', 'mine'], raw.resources])
})

test('a closing spreadsheet keeps what each changed cell held, by row label and header', () => {
  const sheet = (rows: (string | number | null)[][]) => ({ title: 'Plan', sheets: [{ name: 'Tasks', rows }] })
  const opened = gridValue(sheet([['Task', 'Stage', 'Cost'], ['Book venue', 'To do', 300], ['Hire band', 'To do', 900]]), null, null)
  assert.ok(opened)
  // Saved once with the band's stage changed, then opened again and saved with its rows the other way round and its cost cleared.
  const first = normalizeGrid(sheet([['Task', 'Stage', 'Cost'], ['Book venue', 'To do', 300], ['Hire band', 'Doing', 900]]))
  assert.ok(first)
  const closing = (grid: unknown) => gridValue(grid, null, gridWorkbook(normalizeGrid(grid) ?? starterGrid()))
  const kept = closing(first)
  assert.ok(kept?.workbook)
  recordChanges(kept.workbook, opened, first, 'Ana', '2026-12-12T10:00:00.000Z')
  assert.deepEqual(cellChanges(kept.workbook, 'Tasks', 2, 1), [{ was: 'To do', by: 'Ana', at: '2026-12-12T10:00:00.000Z' }])
  assert.deepEqual(cellChanges(kept.workbook, 'Tasks', 1, 1), [])
  const second = normalizeGrid(sheet([['Task', 'Cost', 'Stage'], ['Hire band', null, 'Done'], ['Book venue', 300, 'To do'], ['Print flyers', 40, 'To do']]))
  assert.ok(second)
  const last = closing(second)?.workbook
  assert.ok(last)
  recordChanges(last, kept, second, 'Ben', '2026-12-13T09:00:00.000Z')
  assert.deepEqual(cellChanges(last, 'Tasks', 1, 2), [{ was: 'Doing', by: 'Ben', at: '2026-12-13T09:00:00.000Z' }, { was: 'To do', by: 'Ana', at: '2026-12-12T10:00:00.000Z' }])
  assert.deepEqual(cellChanges(last, 'Tasks', 1, 1), [{ was: 900, by: 'Ben', at: '2026-12-13T09:00:00.000Z' }])
  assert.deepEqual([cellChanges(last, 'Tasks', 2, 2), cellChanges(last, 'Tasks', 3, 1)], [[], []])
})
