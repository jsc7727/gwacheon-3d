// Verify the standalone study and the optional city derivative against each
// other. In snapshot mode the older Sites directory is the only local input.
import assert from 'node:assert/strict'
import {metadata} from './search-content.mjs'
import { createHash } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { crc32, gunzipSync } from 'node:zlib'
import { decode } from './studies/galhyeon-line/codec.js'

const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const archive = new URL('../blender/review-queue/infrastructure/', import.meta.url)
const source = {
  htmlSHA256: '90769d7761edaee33898f670bbefd69f9c4aefd6129f84e4d49af5b1a7000a3c',
  bridgeSHA256: '3b5d11d404469a2e899875408edaca4db915bfbb18070809f1b2a2672b27dbd3',
  geometrySHA256: '9b967f9afb3582fd99362d1cf88cc6229473b595ab811794a4941cd5f9a793b2',
}
const publishedHTML = '7f90a0dc48662a40a7c06d660131143b47dd8c499332b8f34f7568bdd2d2d90e'
const ends = ['A1', 'A2']
const piers = ['A1', ...Array.from({ length: 12 }, (_, i) => 'P' + (i + 1)), 'A2']
const spans = piers.slice(1).map((b, i) => piers[i] + '-' + b)
const ids = [...piers, ...spans, ...ends.flatMap(e => [e + '_approach', e + '_bank'])]
const staticLimit = 25 * 1024 ** 2
const close = (a, b, eps = 0.0001) => assert.ok(Math.abs(a - b) < eps, a + ' differs from ' + b)

async function verifyOriginals() {
  for (const [name, sha] of [
    ['galhyeon-whole/r1/Galhyeon-A1-A2.glb', source.bridgeSHA256],
    ['galhyeon-approach/r1/geometry.json', source.geometrySHA256],
    ['galhyeon-approach/r1/Galhyeon-approaches.html', source.htmlSHA256],
  ]) {
    const digest = createHash('sha256')
    for await (const bytes of createReadStream(new URL(name, archive))) digest.update(bytes)
    assert.equal(digest.digest('hex'), sha, name + ' changed')
  }
  const preview = JSON.parse(await readFile(new URL('galhyeon-approach/r1/preview-build.json', archive), 'utf8'))
  assert.equal(preview.source, source.bridgeSHA256)
  assert.equal(preview.approachSource, source.geometrySHA256)
  assert.equal(preview.sourceNodes, 6108)
  assert.equal(preview.bridgeTriangles, 3812396)
  assert.equal(preview.approachTriangles, 125219)
}

function scripts(html) {
  const records = new Map()
  const code = []
  for (const [, attrs, body] of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi)) {
    const id = attrs.match(/(?:^|\s)id=["'](config|data-[\w-]+)["']/i)?.[1]
    if (!id) {
      code.push(body.trim())
      continue
    }
    assert(!records.has(id), 'Duplicate inline bridge data ' + id)
    const type = attrs.match(/(?:^|\s)type=["']([^"']+)["']/i)?.[1]
    assert.equal(type, id === 'config' ? 'application/json' : 'application/octet-stream', id)
    records.set(id, body.trim())
  }
  assert.deepEqual([...records.keys()].sort(), ['config', ...ids.map(k => 'data-' + k)].sort())
  return { records, code }
}

// Sites may insert its own scripts. Require the original viewer script,
// controls and data bodies themselves rather than hashing the whole response.
function checkPage(local, served, city) {
  // The reviewed viewer is byte-pinned. Account for the exact head added
  // at publish time, then verify every original byte, including its title.
  const enriched=city&&hash(local)!==publishedHTML
  const block='<!--map-head-->\n'+metadata('/galhyeon')+'\n<!--/map-head-->'
  const original='<title>갈현고가교 · A1–A2 · 접속부 각 25m 구간 검토</title>'
  if(enriched){
    assert.equal(Buffer.from(local).toString().split(block).length,2,'Unexpected bridge search markup')
    local=Buffer.from(Buffer.from(local).toString().replace(block,original))
    const live=Buffer.from(served).toString()
    assert(live.includes(block),'Missing bridge search metadata')
    served=Buffer.from(live.replace(block,original))
  }
  assert.equal(hash(local), city ? publishedHTML : source.htmlSHA256, 'Wrong standalone study revision')
  assert(local.length < staticLimit && served.length < staticLimit)
  const text = Buffer.from(local).toString('utf8')
  const remote = Buffer.from(served).toString('utf8')
  if (city) assert(remote.includes('href="/?bridge=galhyeon"'), 'Missing bridge return link')
  const page = scripts(text)
  const response = scripts(remote)
  for (const [id, body] of page.records) {
    assert.equal(hash(response.records.get(id)), hash(body), 'Changed public bridge script ' + id)
  }
  assert.equal(page.code.length, 1, 'Expected one self-contained viewer')
  assert(response.code.some(s => s.includes(page.code[0])), 'Missing or changed bridge viewer code')
  for (const token of ['id="stage"', 'id="stations"', 'id="approaches"', 'id="detail"',
    'id="banks" aria-pressed="true"', 'id="bridgeOnly" aria-pressed="false"',
    'data-end="A1"', 'data-end="A2"', 'data-mode="all" aria-pressed="true"',
    'data-mode="road"', 'data-mode="under"', 'data-mode="top"', '접속부 각 25m · 추정']) {
    assert(remote.includes(token), 'Missing bridge control ' + token)
  }
  return page.records
}

function checkPavement(xyz, indices, sections) {
  // Each carriageway is split at the crown break and has five intervals.
  assert.equal(indices.length, 40 * 3)
  const points = new Set()
  for (const i of indices) points.add([xyz[i * 3], xyz[i * 3 + 1], xyz[i * 3 + 2]].join(','))
  for (const r of sections) {
    for (const x of [-r.leftM, -0.95, 0, 0.95, r.rightM]) {
      const vertex = [r.centre[0] + x * r.across[0], r.crownZ - 0.02 * Math.max(0, Math.abs(x) - 0.95),
        -r.centre[1] - x * r.across[1]].map(Math.fround)
      assert(points.has(vertex.join(',')), 'Missing approach asphalt vertex ' + vertex)
    }
  }
}

function checkColumns(pier, xyz, indices) {
  // Material slot 80 in the pinned A1–A2 GLB is cast concrete. Two 64-sided
  // shafts at this station must be present in the always-visible base layer.
  assert.equal(indices.length, 504 * 3, pier.label + ' cast column index count')
  for (const sign of [-1, 1]) {
    const x = pier.centre[0] + sign * 7.85 * pier.across[0]
    const y = pier.centre[1] + sign * 7.85 * pier.across[1]
    const levels = new Map()
    for (const i of indices) {
      const east = xyz[3 * i], north = -xyz[3 * i + 2], z = xyz[3 * i + 1]
      if (Math.abs(Math.hypot(x - east, y - north) - 1.01) > 0.001) continue
      if (!levels.has(z)) levels.set(z, new Set())
      levels.get(z).add(east + ',' + north)
    }
    const zs = [...levels.keys()]
    assert.equal(zs.length, 2, pier.label + ' shaft base and head')
    for (const ring of levels.values()) assert.equal(ring.size, 64, pier.label + ' shaft ring')
    assert(Math.max(...zs) < pier.crownZ && Math.min(...zs) < pier.groundZs[sign < 0 ? 0 : 1])
  }
}

function unpackScene(records) {
  const config = JSON.parse(records.get('config'))
  const { approaches, chunks, materials } = config
  assert.equal(config.sha, source.bridgeSHA256)
  assert.equal(approaches.sha, source.geometrySHA256)
  assert(approaches.estimate && !approaches.approved && !approaches.applied && !approaches.navigable)
  assert.equal(approaches.parts, 112)
  assert.equal(approaches.triangles, 125219)
  assert.deepEqual(config.piers.map(p => p.label), piers)
  assert.deepEqual(chunks.map(c => c.id), ids)
  let length = 0
  for (let i = 1; i < config.piers.length; i++) {
    const [x, y] = config.piers[i].centre
    const [a, b] = config.piers[i - 1].centre
    length += Math.hypot(x - a, y - b)
  }
  close(length, 532.767, 0.001)
  for (const end of ends) {
    const { sections } = approaches.ends[end]
    assert.deepEqual(sections.map(r => r.distanceM), [0, 5, 10, 15, 20, 25])
    const abutment = config.piers.find(p => p.label === end)
    for (const k of ['centre', 'along', 'across', 'crownZ']) assert.deepEqual(sections[0][k], abutment[k])
    for (let i = 1; i < sections.length; i++) {
      const delta = sections[i].centre.map((v, j) => v - sections[i-1].centre[j])
      close(Math.hypot(...delta), 5, 0.1)
      assert((delta[0] * sections[i].along[0] + delta[1] * sections[i].along[1]) * (end === 'A1' ? -1 : 1) > 4.8)
    }
  }
  const base = [], details = new Map(), zones = []
  let triangles = 0, coarse = 0, columns = 0, pavements = 0
  for (const chunk of chunks) {
    const id = chunk.id
    const packed = Buffer.from(records.get('data-' + id), 'base64')
    const raw = gunzipSync(packed, { maxOutputLength: 8 * 1024 ** 2 })
    assert.equal(raw.length, chunk.bytes, id)
    assert.equal(hash(raw), chunk.sha, id)
    let offset = 0, faces = 0
    const types = new Set(), fineParts = []
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity]
    for (const [category, mat, fine, n, count, width] of chunk.parts) {
      assert(materials[mat] && typeof fine === 'boolean' && n > 0 && count > 0 && count % 3 === 0)
      assert(width === 2 || width === 4)
      const stop = Math.ceil((offset + n * 12 + count * width) / 4) * 4
      assert(stop <= raw.length, 'Truncated triangle data ' + id)
      const xyz = new Float32Array(decode(raw, offset, n, 4, 3).buffer)
      const ix = decode(raw, offset + n * 12, count, width, 1)
      assert(ix.every(i => i < n), id + ' invalid triangle index')
      for (let i = 0; i < xyz.length; i++) {
        const k = i % 3
        min[k] = Math.min(min[k], xyz[i])
        max[k] = Math.max(max[k], xyz[i])
      }
      if (!fine) {
        coarse += count / 3
        types.add(category)
        assert(materials[mat].rgba[3] > 0, id + ' invisible material')
        if (category === 'Pier' && mat === 80) {
          checkColumns(config.piers.find(p => p.label === id), xyz, ix)
          columns += 2
        }
        if (category === 'Approach' && materials[mat].name === 'Asphalt') {
          checkPavement(xyz, ix, approaches.ends[id.slice(0,2)].sections)
          pavements += 2
        }
      }
      faces += count / 3
      const output = fine ? fineParts : base
      output.push(raw.subarray(offset, stop))
      offset = stop
    }
    assert.equal(offset, raw.length, id + ' trailing bytes')
    const expected = spans.includes(id) ? ['Deck', 'Girders'] : ends.includes(id) ? ['Abutment'] :
      id.endsWith('_approach') ? ['Approach'] : id.endsWith('_bank') ? ['Bank'] : ['Pier']
    assert.deepEqual([...types].sort(), expected, id + ' missing visible layer')
    if (id.includes('_')) {
      const end = approaches.ends[id.slice(0,2)]
      assert.equal(faces, id.endsWith('_bank') ? end.bankTriangles : end.triangles - end.bankTriangles)
    }
    assert([...min, ...max].every(Number.isFinite))
    zones.push({ id, min, max, fine: fineParts.length > 0 })
    if (fineParts.length) details.set(id, fineParts)
    triangles += faces
  }
  assert.equal(config.triangles, triangles)
  assert.equal(triangles, 3937615)
  assert.equal(config.coarse, coarse)
  assert.equal(coarse, 1817030)
  assert.equal(columns, 24)
  assert.equal(pavements, 4)
  return { config, zones, streams: new Map([['base', base], ...details]), columns, pavements }
}

export async function verifyBridge({ files, read, index, local, served = local, snapshot = false }) {
  const wire = files.filter(name => /^assets\/bridge-[\w-]+\.(json|bin)$/.test(name))
  const linked = /\bhref=["']\/galhyeon["']/.test(index)
  if (snapshot && !local && !wire.length && !linked) return // Before the standalone page
  assert(local && served && linked, 'Missing Galhyeon page or map link')
  if (!snapshot) await verifyOriginals()
  const scene = unpackScene(checkPage(local, served, !!wire.length))
  const summary = { sections: spans.length, columns: scene.columns, pavements: scene.pavements,
    triangles: scene.config.triangles, visibleTriangles: scene.config.coarse }
  if (wire.length || !snapshot) {
    summary.cityBytes = await checkCityStreams(scene, files, wire, read, snapshot)
  }
  console.log('Verified Galhyeon A1–A2 and both 25 m approaches', summary)
  return summary
}

async function checkCityStreams(scene, files, wire, read, snapshot) {
  const { config, zones, streams } = scene
  const indexes = wire.filter(k => k.endsWith('.json'))
  assert.equal(indexes.length, 1, 'Expected a single bridge manifest')
  const index = indexes[0]
  const encoded = Buffer.from(await read(index))
  assert(encoded.length < staticLimit)
  const digest = hash(encoded)
  assert.equal(index, 'assets/bridge-' + digest.slice(0, 16) + '.json')
  const manifest = JSON.parse(encoded)
  assert.equal(manifest.format, 1)
  assert(manifest.estimate && !manifest.approved && !manifest.applied && !manifest.navigable)
  assert.deepEqual(manifest.source, source)
  for (const k of ['triangles', 'coarse', 'materials', 'chunks']) assert.deepEqual(manifest[k], config[k], k)
  assert.deepEqual(manifest.zones, zones, 'Bridge detail bounds or Y-up frame changed')
  assert.deepEqual(manifest.files.map(f => f.id).sort(), [...streams.keys()].sort(), 'Missing base or detail streams')

  // Follow Vite's main entry and imports, including lazy chunks. A correct
  // file on disk is insufficient if no reachable script requests it.
  const main = files.filter(k => /^assets\/main-[\w-]+\.js$/.test(k))
  assert.equal(main.length, 1, 'Missing main map bundle')
  const pending = [...main], seen = new Set()
  let referenced = false
  while (pending.length && !referenced) {
    const key = pending.shift()
    if (seen.has(key)) continue
    seen.add(key)
    const js = Buffer.from(await read(key))
    if (js.includes(index) && js.includes(digest)) {
      referenced = true
      break
    }
    for (const candidate of files) {
      if (candidate.endsWith('.js') && !seen.has(candidate) && js.includes(candidate.split('/').at(-1))) {
        pending.push(candidate)
      }
    }
  }
  assert(referenced, 'Map does not reference the hashed bridge index')
  const runtime = snapshot ? null : await import('./bridge-stream.js')
  const checkedBytes = new Map([[index, encoded]])
  const unused = new Set(wire.filter(k => k.endsWith('.bin')))
  let bytes = encoded.length
  for (const file of manifest.files) {
    const { id } = file
    assert.equal(file.file, 'assets/bridge-' + file.encodedSHA256.slice(0, 16) + '.bin', id)
    assert(unused.delete(file.file), 'Missing or duplicated bridge asset ' + id)
    const packed = Buffer.from(await read(file.file))
    assert.equal(packed.length, file.encodedLength, id)
    assert(packed.length <= staticLimit && hash(packed) === file.encodedSHA256, 'Compressed bridge hash ' + id)
    bytes += packed.length
    // Independently reconstruct the expected stream from each original
    // standalone HTML chunk. This checks its padding and batch order too.
    const expected = Buffer.concat(streams.get(id))
    assert.equal(file.length, expected.length, id)
    const raw = gunzipSync(packed, { maxOutputLength: expected.length })
    assert.equal(hash(raw), file.sha256, 'Bridge raw hash ' + id)
    assert.equal(crc32(raw), file.crc32, 'Bridge raw CRC ' + id)
    assert(raw.equals(expected), 'Standalone and city streams differ for ' + id)
    if (runtime) {
      checkedBytes.set(file.file, packed)
      const rendered = await runtime.unpackBridge(manifest, id, new Uint8Array(packed))
      const count = rendered.reduce((n, g) => n + g.indices.length / 3, 0)
      const target = id === 'base' ? config.coarse : config.chunks.find(c => c.id === id).parts
        .reduce((n, [, , fine, , indices]) => n + (fine ? indices / 3 : 0), 0)
      assert.equal(count, target, 'Runtime triangle count ' + id)
      if (id === 'base') {
        assert.deepEqual([...new Set(rendered.map(g => g.category))].sort(),
          ['Abutment', 'Approach', 'Bank', 'Deck', 'Girders', 'Pier'])
      }
    }
  }
  assert.equal(unused.size, 0, 'Unreferenced bridge files')
  assert(bytes < 3900000, 'Compact bridge exceeds static asset budget')
  if (runtime) {
    for (const p of config.piers) {
      const eye = { x: p.centre[0], y: p.crownZ + 1.65, z: -p.centre[1] }
      assert.deepEqual(runtime.planDetails(zones, eye, { mapWidth: 200 }), [], 'Unexpected distant details')
      for (const mapWidth of [0, 50]) {
        const selected = runtime.planDetails(zones, eye, { mapWidth })
        assert(selected.includes(p.label) && selected.length <= 5 && selected.every(k => streams.has(k)),
          'Missing nearby detail at ' + p.label)
      }
    }
    await checkVisibility(checkedBytes, index, digest, config)
  }
  return bytes
}

// Run the deployed loader with the bytes just received. No browser, remote
// fetch, canvas or GPU is needed to inspect this Three.js scene graph.
async function checkVisibility(bytes, index, digest, config) {
  const { loadBridge } = await import('./bridge-model.js')
  const origin = 'https://bridge.invalid/'
  const errors = []
  const model = await loadBridge({
    manifestUrl: origin + index, manifestSHA256: digest, onError: e => errors.push(e),
    request: async url => {
      assert(url.startsWith(origin) && bytes.has(url.slice(origin.length)), 'Unexpected model resource ' + url)
      return new Response(bytes.get(url.slice(origin.length)))
    },
  })
  const { group } = model
  try {
    assert(group.visible && model.stats().visible && group.userData.notNavigable)
    const visible = new Set()
    let triangles = 0
    group.traverseVisible(node => {
      if (!node.isMesh || !node.material.visible || node.material.opacity <= 0) return
      visible.add(node.userData.category)
      triangles += node.geometry.index.count / 3
    })
    assert.equal(triangles, config.coarse, 'Visible base triangle count')
    assert.deepEqual([...visible].sort(), ['Abutment', 'Approach', 'Bank', 'Deck', 'Girders', 'Pier'])
    for (const label of ['A1', 'P6', 'A2']) {
      const p = config.piers.find(s => s.label === label)
      const camera = { position: { x: p.centre[0], y: p.crownZ + 1.65, z: -p.centre[1] } }
      model.update(camera)
      const deadline = Date.now() + 15000
      while (model.stats().loading || model.stats().pending.length) {
        assert(Date.now() < deadline, 'Nearby bridge data stalled at ' + label)
        await new Promise(resolve => setTimeout(resolve, 5))
      }
      assert.deepEqual(errors, [])
      assert(model.stats().details.includes(label), 'Missing detail meshes at ' + label)
      group.visible = false
      model.update(camera)
      assert(!model.stats().visible && model.stats().detailTriangles === 0)
      group.visible = true
    }
  } finally {
    model.dispose()
  }
  assert.equal(model.stats().triangles, 0)
}
