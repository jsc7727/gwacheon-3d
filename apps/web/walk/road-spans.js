// Distances are measured along the smoothed polyline, in district metres.
// A marked crossing has cost 1 even where its polygon overlaps a road.
const ROAD = 48

export function roadSpans(points, grid, [west, south, east, north]) {
  const width = east - west, height = north - south
  if (grid.length !== width * height) throw new Error('Wrong walking grid size')
  const spans = []
  let distance = 0
  for (let k = 1; k < points.length; k++) {
    const [x, y] = points[k - 1]
    const dx = points[k][0] - x, dy = points[k][1] - y
    const length = Math.hypot(dx, dy)
    if (!Number.isFinite(length)) throw new Error('Invalid walking route segment')
    if (!length) continue
    const sx = Math.sign(dx), sy = Math.sign(dy)
    // At a boundary, enter the cell in the direction of travel. A line
    // running along a boundary uses the same floor convention as the grid.
    let i = sx < 0 ? Math.ceil(x - west) - 1 : Math.floor(x - west)
    let j = sy < 0 ? Math.ceil(y - south) - 1 : Math.floor(y - south)
    let t = 0
    while (t < 1) {
      // Compute each intersection from the segment origin to avoid
      // accumulating error. A corner advances both axes at once.
      const tx = sx ? (west + i + (sx > 0 ? 1 : 0) - x) / dx : Infinity
      const ty = sy ? (south + j + (sy > 0 ? 1 : 0) - y) / dy : Infinity
      const next = Math.min(tx, ty, 1)
      if (next > t && i >= 0 && i < width && j >= 0 && j < height && grid[j * width + i] === ROAD) {
        const start = distance + t * length, end = distance + next * length
        const last = spans.at(-1)
        if (last && last[1] === start) last[1] = end
        else spans.push([start, end])
      }
      if (tx <= ty) i += sx
      if (ty <= tx) j += sy
      t = next
    }
    distance += length
  }
  return spans
}

// points begins at the current projection. offset is the length already
// discarded from the original route, whose distance scale spans still use.
export function roadPieces(points, spans, offset = 0) {
  const pieces = []
  let index = 0, piece, at = offset
  for (let i = 1; i < points.length && index < spans.length; i++) {
    const [x, y] = points[i - 1], [u, v] = points[i]
    const length = Math.hypot(u - x, v - y)
    if (!length) continue
    const end = at + length
    function position(m) {
      if (m <= at) return [x, y]
      if (m >= end) return [u, v]
      const t = (m - at) / length
      return [x + (u - x) * t, y + (v - y) * t]
    }
    while (index < spans.length && spans[index][0] < end) {
      const [lo, hi] = spans[index]
      if (hi > at) {
        if (!piece) {
          piece = [position(lo)]
          pieces.push(piece)
        }
        piece.push(position(hi))
      }
      if (hi > end) break
      index++
      piece = undefined
    }
    at = end
  }
  return pieces
}
