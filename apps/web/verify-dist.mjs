import { gunzipSync, zstdDecompressSync, crc32 } from 'node:zlib'
import { createHash } from 'node:crypto'
import { readFile, readdir, stat } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { join, relative } from 'node:path'
import assert from 'node:assert/strict'
import { verifyBlends } from './verify-blends.mjs'
import { verifyBridge } from './verify-bridge.mjs'
import { meshInputs } from './mesh-plugin.mjs'

const dir = fileURLToPath(new URL('./dist/', import.meta.url))
const manifest = JSON.parse(await readFile(new URL('../../packages/assets/dist/city.json', import.meta.url), 'utf8'))
const entries = await readdir(dir, { recursive: true, withFileTypes: true })
const files = entries.filter(e => e.isFile()).map(e => relative(dir, join(e.parentPath, e.name)).replaceAll('\\', '/'))

// Use the Workers Free limits even for local previews.
assert.ok(files.length <= 20_000, 'Workers static asset count exceeded')
let largest = 0, total = 0
for (const name of files) {
  const { size } = await stat(join(dir, name))
  assert.ok(size <= 25 * 1024 * 1024, 'Workers static file too large: ' + name)
  largest = Math.max(largest, size)
  total += size
}
assert.ok(total < 256 * 1024 ** 2, 'Sites expanded archive limit exceeded')
for (const name of ['_headers', 'index.html', 'survey.html', 'road-review.html', 'galhyeon.html']) assert.ok(files.includes(name), 'Missing ' + name)
console.log('Workers static files:', files.length, 'Largest file:', largest, 'bytes, total:', total)

export function asset(prefix, extension) {
  const matches = files.filter(f => f.startsWith('assets/' + prefix + '-') && f.endsWith(extension))
  assert.equal(matches.length, 1, 'Expected a single hashed asset for ' + prefix)
  return matches[0]
}

export async function verifyWalkGrid(read) {
  const name = asset('walk-grid', '.bin')
  const bytes = await read(name)
  const raw = await readFile(new URL('../../packages/assets/walk-grid.bin', import.meta.url))
  const hash = createHash('sha256').update(bytes).digest('hex').slice(0, 16)
  assert.equal(name, 'assets/walk-grid-' + hash + '.bin', 'Walking grid cache key mismatch')
  assert.ok(bytes.length < raw.length, 'Expected a compressed walking grid')
  assert.ok(raw.equals(gunzipSync(bytes, { maxOutputLength: raw.length })), 'Walking grid mismatch')
  console.log('Verified walking grid', bytes.length, 'packed bytes,', raw.length, 'raw bytes')
}

export async function verifyMeshes(read) {
  const digest = data => createHash('sha256').update(data).digest('hex')
  const scripts = await Promise.all(files.filter(f => f.startsWith('assets/') && f.endsWith('.js'))
    .map(name => readFile(join(dir, name), 'utf8')))
  for (const [prefix, source] of meshInputs) {
    const name = asset(prefix, '.bin')
    assert(!files.some(f => f.startsWith('assets/' + prefix + '-') && f.endsWith('.glb')), 'Duplicate raw ' + prefix)
    const bytes = await read(name)
    const raw = await readFile(source)
    const packedHash = digest(bytes), rawHash = digest(raw)
    assert.equal(name, 'assets/' + prefix + '-' + packedHash.slice(0,16) + '.bin', prefix + ' cache key')
    assert(scripts.some(js => js.includes(name) && js.includes(packedHash) && js.includes(rawHash)),
      'Missing mesh descriptor ' + prefix)
    assert(bytes.length < raw.length, 'Expected compressed ' + prefix)
    const decoded = zstdDecompressSync(bytes, {maxOutputLength:raw.length})
    assert(raw.equals(decoded), 'Restored GLB differs from original ' + prefix)
    console.log('Verified', prefix, bytes.length, 'packed bytes,', raw.length, 'restored bytes, SHA-256', rawHash)
  }
}

export async function verifyRapier(read) {
  if (!files.some(f => f.startsWith('assets/rapier2d-') && f.endsWith('.bin'))) {
    const walk = await readFile(join(dir, asset('walk', '.js')), 'utf8')
    assert.ok(!walk.includes('assets/rapier2d-'), 'Missing referenced Rapier WASM')
    console.warn('Rapier uses the original inline initializer')
    return
  }
  const name = asset('rapier2d', '.bin')
  const packed = await read(name)
  const wasm = await readFile(new URL('rapier_wasm2d_bg.wasm', import.meta.resolve('@dimforge/rapier2d-compat')))
  const hash = createHash('sha256').update(packed).digest('hex').slice(0, 16)
  assert.equal(name, 'assets/rapier2d-' + hash + '.bin', 'Rapier cache key mismatch')
  assert.ok(wasm.equals(gunzipSync(packed, { maxOutputLength: wasm.length })), 'Rapier WASM mismatch')
  console.log('Verified Rapier WASM', packed.length, 'packed bytes,', wasm.length, 'raw bytes')
}

// Both the local filesystem and the HTTP smoke test must reproduce the
// packaged GLB exactly. Reading one part at a time bounds memory use.
export async function verifyCity(read) {
  let length = 0
  const hash = createHash('sha256')
  for (const part of manifest.parts) {
    const name = asset(part.file.replace(/\.bin$/, ''), '.bin')
    const packed = await read(name)
    assert.ok(['gzip','zstd'].includes(manifest.format))
    assert.equal(packed.byteLength,part.encodedLength,name)
    const zstd=manifest.format==='zstd'
    const decode=zstd?zstdDecompressSync:gunzipSync
    if(zstd)assert.equal(crc32(packed),part.encodedCRC32,'Wire CRC '+name)
    const data=decode(packed,{maxOutputLength:part.length})
    if(zstd)assert.equal(crc32(data),part.crc32,'Decoded CRC '+name)
    assert.equal(data.byteLength, part.length, name)
    length += data.byteLength
    hash.update(data)
  }
  assert.equal(length, manifest.length)
  assert.equal(hash.digest('hex'), manifest.sha256, 'City SHA-256 mismatch')
  console.log('Verified', manifest.parts.length, 'city parts,', length, 'bytes, SHA-256', manifest.sha256)
}
export const verifyDownloads = read => verifyBlends(files, read)
const readDist = name => readFile(join(dir, name))
export async function verifyMapBridge(read = readDist, served) {
  const local = await readDist('galhyeon.html')
  if (served) assert(local.equals(served), 'Worker standalone bridge differs from the build')
  // Workers must deliver the same compressed bytes as the tested release.
  const checked = read === readDist ? read : async name => {
    const bytes = await read(name)
    assert((await readDist(name)).equals(bytes), 'Worker response differs: ' + name)
    return bytes
  }
  const index = (await readDist('index.html')).toString('utf8')
  for (const id of ['bridgeFocus', 'bridgeCard', 'bridgeWalk']) {
    assert(index.includes('id="' + id + '"'), 'Missing map control ' + id)
  }
  return verifyBridge({files, read: checked, index, local, served})
}
// Worker and current-release checks provide their own reader. Decode the
// local city here only when this CLI is checking the build itself.
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await verifyMapBridge()
  await verifyWalkGrid(readDist)
  await verifyRapier(readDist)
  await verifyMeshes(readDist)
  if (files.some(name => name.startsWith('assets/blend-index-'))) {
    const index = asset('blend-index', '.json')
    const sha = createHash('sha256').update(await readDist(index)).digest('hex')
    const main = await readDist(asset('main', '.js'))
    assert(main.includes(index) && main.includes(sha), 'Blender index missing from the main entry')
  }
  await verifyDownloads(readDist)
  await verifyCity(readDist)
}
