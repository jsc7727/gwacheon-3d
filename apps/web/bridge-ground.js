import {BufferGeometry, Float32BufferAttribute, Matrix4} from 'three'

// Galhyeon approach r1/city/context.json, terminalPlanes.{A1,A2}.{end,far}.
// The two full-width outer cuts already include the 25 m approach at each
// end. ENU east,north become x,-z in the untransformed web GLB.
export const bridgeEnds = Object.freeze([
  Object.freeze([-431.234749434, -56.681058591, -.8165257866935078, .5773089637833005]),
  Object.freeze([56.312642844, -375.853518628, .8376941970871964, -.5461395720568482]),
])
const identity = new Matrix4()
const names = ['Highway_Cover', 'Highway_Alu']
const requireLayer = (ok, name) => {
  if (!ok) throw Error('Cannot cut bridge overlay ' + name)
}
const distance = ([x, north, dx, dn], p) => (p[0] - x) * dx + (-p[2] - north) * dn

// Match galhyeon_approach_copy.cut_vertex: store the boundary on the
// retained side, within one or two float32 steps of the intersection.
function roundBoundary(p, plane) {
  const xyz = new Float32Array(p.slice(0, 3))
  const bits = new Uint32Array(xyz.buffer)
  const i = Math.abs(plane[2]) >= Math.abs(plane[3]) ? 0 : 2
  const sign = i === 0 ? plane[2] : -plane[3]
  for (let step = 0; step < 2 && distance(plane, xyz) < 0; step++) {
    bits[i] += Math.sign(xyz[i]) === Math.sign(sign) ? 1 : -1
  }
  requireLayer(distance(plane, xyz) >= 0 && distance(plane, xyz) < .00007, 'precision')
  p.splice(0, 3, ...xyz)
  return p
}

function clipped(mesh) {
  const src = mesh.geometry
  const {position, normal, uv} = src.attributes
  mesh.updateWorldMatrix(true, false)
  requireLayer(mesh.userData.layer === 'Highway' && !mesh.userData.ranges &&
    mesh.matrixWorld.equals(identity) && src.index && !src.groups.length &&
    position?.itemSize === 3 && normal?.itemSize === 3 && uv?.itemSize === 2 &&
    Object.keys(src.attributes).length === 3, mesh.name)
  const points = Array.from({length: position.count}, (_, i) => [
    position.getX(i), position.getY(i), position.getZ(i),
    normal.getX(i), normal.getY(i), normal.getZ(i), uv.getX(i), uv.getY(i),
  ])
  const pos = [], normals = [], tex = [], indices = []
  const ids = new Map()
  function append(id, p) {
    if (ids.has(id)) return ids.get(id)
    const index = pos.length / 3
    pos.push(p[0], p[1], p[2])
    normals.push(p[3], p[4], p[5])
    tex.push(p[6], p[7])
    ids.set(id, index)
    return index
  }

  // Keep just the two exterior half-spaces. Clip crossing faces, never
  // classify by centroid. Attribute interpolation preserves split UV seams.
  const cuts = [0, 0]
  for (let i = 0; i < src.index.count; i += 3) {
    const tri = [src.index.getX(i), src.index.getX(i+1), src.index.getX(i+2)]
    for (const [side, plane] of bridgeEnds.entries()) {
      const d = tri.map(a => distance(plane, points[a]))
      if (Math.max(...d) <= 0) continue
      const polygon = []
      for (let j = 0; j < 3; j++) {
        const k = (j+1)%3
        const a = tri[j], b = tri[k]
        if (d[j] >= 0) polygon.push(append(a, points[a]))
        if (d[j]*d[k] < 0) {
          const t = d[j] / (d[j]-d[k])
          const v = points[a].map((x, n) => x + (points[b][n] - x)*t)
          polygon.push(append(side + '/' + Math.min(a,b) + '/' + Math.max(a,b), roundBoundary(v,plane)))
          cuts[side]++
        }
      }
      for (let j = 1; j < polygon.length-1; j++) indices.push(polygon[0], polygon[j], polygon[j+1])
    }
  }
  requireLayer(cuts.every(n => n > 0) && indices.length < src.index.count, mesh.name)
  const output = new BufferGeometry()
  output.setAttribute('position', new Float32BufferAttribute(pos,3))
  output.setAttribute('normal', new Float32BufferAttribute(normals,3))
  output.setAttribute('uv', new Float32BufferAttribute(tex,2))
  output.setIndex(indices)
  output.computeBoundingBox()
  output.computeBoundingSphere()
  return output
}

// Called after the city mesh map is complete. Change only two geometry
// references; the map, solo view and walk continue managing visibility.
// Use originals for footfall so loading or toggling the bridge cannot change
// the simulation, even when street walking starts with the bridge enabled.
export function bridgeGround(objects) {
  const originals = new Map(objects)
  const layers = names.map(name => {
    const mesh = objects.get(name)
    requireLayer(mesh?.isMesh && mesh.name === name, name)
    const source = mesh.geometry
    originals.set(name, {geometry: source, position: mesh.position, userData: mesh.userData, name})
    return {mesh, source, cut: clipped(mesh)}
  })
  let disposed = false
  function set(on) {
    if (disposed) return
    for (const {mesh, source, cut} of layers) mesh.geometry = on ? cut : source
  }
  function dispose() {
    if (disposed) return
    set(false)
    for (const {cut} of layers) cut.dispose()
    disposed = true
  }
  return {set, originals, dispose}
}
