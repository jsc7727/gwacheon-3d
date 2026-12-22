import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { roadSpans, roadPieces } from './road-spans.js'
import { createRouter } from './route.js'
import { smoothRoute } from './sightline.js'

function near(a, b) {
  assert.ok(Math.abs(a - b) < 1e-8, a + ' != ' + b)
}
function length(line) {
  return line.slice(1).reduce((m, [x, y], i) => m + Math.hypot(x - line[i][0], y - line[i][1]), 0)
}

const row = Uint8Array.of(48, 48, 1, 48, 12, 32, 0, 14, 48)
const bounds = [-4, -2, 5, -1]
const start = [-3.5, -1.5], end = [4.5, -1.5]
assert.deepEqual(roadSpans([], row, bounds), [])
assert.deepEqual(roadSpans([start, start], row, bounds), [])
assert.deepEqual(roadSpans([start, start, end], row, bounds), [[0, 1.5], [2.5, 3.5], [7.5, 8]])
assert.deepEqual(roadSpans([end, start], row, bounds), [[0, .5], [4.5, 5.5], [6.5, 8]])
assert.deepEqual(roadSpans([[0, -1.5], [-4, -1.5]], row, bounds), [[0, 1], [2, 4]])
assert.deepEqual(roadSpans([[5, -1.5], [6, -1.5]], row, bounds), [])
assert.throws(() => roadSpans([], row, [0, 0, 3, 2]), /size/)
assert.throws(() => roadSpans([start, [Infinity, 1]], row, bounds), /segment/)

// Corner contact alone has no road length. Consecutive diagonal cells merge.
const diagonal = [[.5, .5], [2.5, 2.5]], box = [0, 0, 3, 3]
assert.deepEqual(roadSpans(diagonal, Uint8Array.of(1,48,1,48,1,48,1,48,1), box), [])
const diag = roadSpans(diagonal, Uint8Array.of(48,1,1,1,48,1,1,1,1), box)
assert.equal(diag.length, 1)
near(diag[0][1], 1.5 * Math.SQRT2)

const turns = [[.5,.5], [1.5,.5], [1.5,.5], [1.5,2.5], [.5,2.5], [1.5,2.5], [2.5,2.5]]
const spans = roadSpans(turns, Uint8Array.of(1,48,1,1,48,1,48,48,1), box)
assert.deepEqual(spans, [[.5, 5.5]])
assert.deepEqual(roadPieces(turns, spans), [[[1,.5],[1.5,.5],[1.5,2.5],[.5,2.5],[1.5,2.5],[2,2.5]]])
assert.deepEqual(roadPieces([[1.5,2], ...turns.slice(3)], spans, 2.5),
  [[[1.5,2],[1.5,2.5],[.5,2.5],[1.5,2.5],[2,2.5]]])
assert.deepEqual(roadPieces([[2,2.5], [2.5,2.5]], spans, 5.5), [])
assert.deepEqual(roadPieces([[0,0], [6,0]], [[0,1], [2,4], [5,7], [8,11]], 3),
  [[[0,0],[1,0]], [[2,0],[4,0]], [[5,0],[6,0]]])
assert.deepEqual(roadPieces([start, start], [[0,1]]), [])

// Independent reference: sort all grid-line intersections, then classify
// each open interval at its midpoint. This also checks the real origin.
function reference(points, cells, [west, south, east]) {
  const result = []
  let m = 0
  for (let i = 1; i < points.length; i++) {
    const [x, y] = points[i - 1], [u, v] = points[i]
    const len = Math.hypot(u - x, v - y)
    const cuts = new Set([0, 1])
    for (const [a, b] of [[x,u], [y,v]]) {
      for (let k = Math.floor(Math.min(a,b)) + 1; k < Math.max(a,b); k++) cuts.add((k-a)/(b-a))
    }
    let t = 0
    for (const next of [...cuts].sort((a,b) => a-b)) {
      const mid = (t + next) / 2
      const xi = Math.floor(x + mid * (u-x) - west), yi = Math.floor(y + mid * (v-y) - south)
      if (next > t && len && cells[yi * (east-west) + xi] === 48) {
        const from = m + t * len, to = m + next * len
        if (result.at(-1)?.[1] === from) result.at(-1)[1] = to
        else result.push([from, to])
      }
      t = next
    }
    m += len
  }
  return result
}
const asset = name => readFileSync(new URL('../../../packages/assets/' + name, import.meta.url))
const walk = JSON.parse(asset('walk.json')), stops = JSON.parse(asset('stops.json'))
const grid = new Uint8Array(asset('walk-grid.bin'))
const route = createRouter(grid, walk.bounds)
const [west, south, east] = walk.bounds
const road = ([x,y]) => grid[Math.floor(y-south) * (east-west) + Math.floor(x-west)] === 48
const pairs = [['B_12092','B_12551'], ['B_12456','B_12211'], ['B_12460','B_13192']]
let count = 0
let testedBoundary = false
for (const [from, to] of pairs) {
  const raw = route(walk.starts[from], stops[to], { allCells: true })
  const first = raw.findIndex(road)
  if (first > 0) {
    const edge = raw.slice(first-1, first+1)
    const m = length(edge)
    assert.deepEqual(roadSpans(edge, grid, walk.bounds), [[m/2,m]])
    assert.deepEqual(roadSpans(edge.reverse(), grid, walk.bounds), [[0,m/2]])
    testedBoundary = true
  }
  const line = smoothRoute(raw, grid, walk.bounds)
  assert.ok(line.length > 1)
  assert.deepEqual(line.at(-1), stops[to])
  const hits = roadSpans(line, grid, walk.bounds)
  assert.deepEqual(hits, reference(line, grid, walk.bounds))
  const pieces = roadPieces(line, hits)
  assert.equal(pieces.length, hits.length)
  hits.forEach(([a,b], i) => {
    assert.ok(a > 0 && b < length(line) && a < b)
    near(length(pieces[i]), b-a)
  })
  // Reclip the actual path halfway through its first road interval.
  if (hits.length) {
    count += hits.length
    const offset = (hits[0][0] + hits[0][1]) / 2
    let m = 0
    for (let i = 1; i < line.length; i++) {
      const p = line[i-1], q = line[i], size = length([p,q])
      if (m + size >= offset) {
        const projected = p.map((x,j) => x + (q[j]-x) * (offset-m) / size)
        const rest = roadPieces([projected, ...line.slice(i)], hits, offset)
        assert.deepEqual(rest[0][0], projected)
        near(length(rest[0]), hits[0][1] - offset)
        break
      }
      m += size
    }
  }
}
assert.ok(count > 0, 'Expected cost-48 intervals on at least one route')
assert.ok(testedBoundary)
console.log('Road intervals and clipped geometry verified on', pairs.length, 'routes and', count, 'spans')
