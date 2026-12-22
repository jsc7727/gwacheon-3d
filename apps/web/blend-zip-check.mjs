// Standalone, full archive regression. Run after regenerating both asset trees:
// node apps/web/blend-zip-check.mjs [--dist /path/to/apps/web/dist]
// Each simulated download uses the production ZIP function. No HTTP or disk writes.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync } from 'node:fs'
import { resolve } from 'node:path'
import { setImmediate } from 'node:timers/promises'
import { fileURLToPath } from 'node:url'
import { parseArgs } from 'node:util'
import { crc32 } from 'node:zlib'
import { unzipSync } from 'fflate'
import { buildingZip, parseIndex } from './blend-download.js'
import { isBlendAsset } from './verify-blends.mjs'

const { values } = parseArgs({ options: { dist: { type: 'string' } } })
const root = fileURLToPath(new URL('../../packages/assets/', import.meta.url))
const dist = values.dist ? resolve(values.dist) : fileURLToPath(new URL('dist/', import.meta.url))
const asset = name => readFileSync(resolve(root, name))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const sameSet = (a, b, message) => assert.deepEqual([...a].sort(), [...b].sort(), message)

function unpack(bytes, title) {
  // The result object alone would silently collapse duplicate ZIP names.
  const names = new Set()
  return unzipSync(bytes, { filter({ name }) {
    assert(!names.has(name), title + ' duplicate entry ' + name)
    names.add(name)
    return true
  } })
}

const { buildings } = JSON.parse(asset('map.json'))
const ids = Object.keys(buildings).filter(id => buildings[id].height > 0).sort()
assert.equal(ids.length, 371, 'Expected 371 height-linked buildings')
const manifest = asset('dist/textures.json')
const textures = JSON.parse(manifest)
sameSet(Object.keys(textures), ids, 'Building texture manifest IDs')
sameSet(readdirSync(resolve(root, 'dist/buildings')).filter(n => n.endsWith('.blend')),
  ids.map(id => id + '.blend'), 'Individual Blender files')

const labels = new Map()
const maps = new Set()
for (const id of ids) {
  assert.match(id, /^B_\d+$/)
  const { name, unit } = buildings[id]
  // Match the name used by the inspector, including the original Korean unit.
  labels.set(id, id + ' ' + [name, unit].filter(Boolean).join(' ').replace(/[\\/:*?"<>|]/g, '_'))
  const list = textures[id]
  assert(Array.isArray(list) && new Set(list).size === list.length, id + ' material list')
  for (const file of list) {
    assert.match(file, /^[A-Za-z0-9_-]+\.jpg$/)
    maps.add(file)
  }
}
assert(maps.size > 0, 'Empty PBR catalog')

function reference() {
  const archive = unpack(asset('Gwacheon-buildings.zip'), 'District ZIP')
  const blends = Array.from(labels.values(), label => label + '.blend')
  const pbr = Array.from(maps, name => 'pbr/' + name)
  sameSet(Object.keys(archive), ['목록.csv', 'textures.json', ...blends, ...pbr], 'District ZIP inventory')
  assert(archive['목록.csv'].length > 0, 'Empty listing')
  assert.equal(sha(archive['textures.json']), sha(manifest), 'Original dependency manifest')
  return new Map([...blends, ...pbr].map(path => [path, sha(archive[path])]))
}
const expected = reference()

const files = readdirSync(resolve(dist, 'assets')).map(name => 'assets/' + name)
const manifestFiles = files.filter(file => /^assets\/blend-index-.*\.json$/.test(file))
assert.equal(manifestFiles.length, 1, 'Expected one packed Blender index in ' + dist)
const [file] = manifestFiles
const bytes = readFileSync(resolve(dist, file))
const info = { file, length: bytes.length, sha256: sha(bytes), crc32: crc32(bytes) }
assert.equal(file, 'assets/blend-index-' + info.sha256.slice(0, 20) + '.json', 'Index hash')
const index = parseIndex(bytes)
sameSet(Object.keys(index.entries), ids, 'Packed model IDs')
sameSet(Object.keys(index.textures), maps, 'Packed texture names')

const available = new Set(files.filter(isBlendAsset))
available.delete(file)
const used = new Set()
function requirePart(prefix, part) {
  assert.equal(part.file, 'assets/' + prefix + '-' + part.sha256.slice(0, 20) + '.bin')
  assert(available.delete(part.file), 'Missing or duplicate packed file ' + part.file)
}
for (const id of ids) {
  const entry = index.entries[id]
  assert.equal(entry.original.sha256, expected.get(labels.get(id) + '.blend'), id + ' indexed SHA-256')
  if (entry.body) requirePart(id, entry.body)
  for (const [, n] of entry.inserts) {
    assert(Number.isSafeInteger(n) && index.shared[n], 'Invalid frame reference for ' + id)
    used.add(n)
  }
}
for (const part of index.shared) requirePart('blend-frame', part)
assert.equal(used.size, index.shared.length, 'Unused shared frames')
assert.equal(available.size, 0, 'Unexpected packed or legacy model files')

const urls = new Map()
for (const name of maps) {
  assert.equal(index.textures[name].sha256, expected.get('pbr/' + name), name + ' indexed SHA-256')
  const candidates = files.filter(f => f.startsWith('assets/' + name.slice(0, -4) + '-') && f.endsWith('.jpg'))
  assert.equal(candidates.length, 1, 'Expected exactly one built texture for ' + name)
  urls.set(name, candidates[0])
}

async function verify(mode, folder, source, textureURL) {
  let entries = 0, blendBytes = 0, zipBytes = 0, peakMaterials = 0
  const verified = new Set()
  for (const [id, label] of labels) {
    const names = textures[id]
    const title = mode + ' ' + id
    let active = 0
    async function request(path, { signal }) {
      assert(!signal.aborted, title + ' aborted')
      const material = path.endsWith('.jpg')
      if (material) peakMaterials = Math.max(peakMaterials, ++active)
      try {
        await setImmediate()
        assert.match(path, /^(?:assets|dist\/buildings|pbr)\/[\w-]+\.(?:blend|jpg|json|bin)$/)
        return new Response(readFileSync(resolve(folder, path)))
      } finally {
        if (material) active--
      }
    }
    let zip
    try {
      zip = await buildingZip(id, label, source, names, textureURL, { request })
    } catch (cause) {
      throw new Error(title + ' ZIP creation failed', { cause })
    }
    const contents = unpack(zip, title)
    const paths = [label + '.blend', ...names.map(t => 'pbr/' + t)]
    assert.deepEqual(Object.keys(contents), paths, title + ' names and order')
    for (const path of paths) {
      assert.equal(sha(contents[path]), expected.get(path), title + ' SHA-256 ' + path)
      verified.add(path)
    }
    entries += paths.length
    blendBytes += contents[paths[0]].byteLength
    zipBytes += zip.byteLength
  }
  sameSet(verified, expected.keys(), mode + ' model and texture coverage')
  assert(peakMaterials > 0 && peakMaterials <= 4, mode + ' texture concurrency')
  const totals = { buildings: labels.size, textures: maps.size, entries, blendBytes, zipBytes }
  console.log('Verified', mode, totals, { peakMaterials })
  return totals
}

const raw = Object.fromEntries(ids.map(id => [id, 'dist/buildings/' + id + '.blend']))
const dev = await verify('raw', root, { raw }, name => 'pbr/' + name)
const packed = await verify('packed', dist, { index: info, base: '' }, name => urls.get(name))
assert.deepEqual(packed, dev, 'Raw and packed download totals')
console.log('Verified ZIP contents against Gwacheon-buildings.zip', { sharedFrames: used.size })
