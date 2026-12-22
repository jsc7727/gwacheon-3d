import { createHash } from 'node:crypto'
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { crc32, zstdCompressSync, constants } from 'node:zlib'
import assert from 'node:assert/strict'
import { normalizePath } from 'vite'

const source = normalizePath(fileURLToPath(new URL('blend-assets.js', import.meta.url)))
const assets = new URL('../../packages/assets/', import.meta.url)
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const describe = bytes => ({ length: bytes.length, sha256: hash(bytes), crc32: crc32(bytes) })

// Blender writes independent Zstandard frames followed by a skippable seek
// table. Walk frame boundaries, never search for magic bytes inside a block.
// All headers, checksums and the original seek table remain byte-for-byte.
export function frames(bytes) {
  const parts = []
  let pos = 0
  function advance(n) {
    pos += n
    assert(pos <= bytes.length, 'Truncated Blender frame')
  }
  while (pos < bytes.length) {
    const start = pos
    const magic = bytes.readUInt32LE(pos)
    advance(4)
    if ((magic >>> 4) === 0x184d2a5) {
      advance(4 + bytes.readUInt32LE(pos))
    } else {
      assert.equal(magic, 0xfd2fb528, 'Invalid Blender frame magic')
      const flags = bytes[pos]
      const single = Boolean(flags & 32)
      assert(!(flags & 8), 'Reserved Zstandard frame bit')
      advance(1 + Number(!single) + [0,1,2,4][flags & 3] + [Number(single),2,4,8][flags >>> 6])
      for (;;) {
        const header = bytes.readUIntLE(pos, 3)
        const type = (header >>> 1) & 3
        assert(type !== 3 && (header >>> 3) <= 131072, 'Invalid Zstandard block')
        advance(3 + (type === 1 ? 1 : header >>> 3))
        if (header & 1) break
      }
      if (flags & 4) advance(4)
    }
    parts.push(bytes.subarray(start, pos))
  }
  assert(parts.length && bytes.readUInt32LE(0) === 0xfd2fb528, 'Expected Zstandard Blender data')
  return parts
}

// Equal byte runs also occur *inside* otherwise distinct frames. Content
// boundaries realign after small changes. Neither a Zstd block nor the
// retained remainder has to decode independently: v1 inserts byte ranges
// before verifying and returning the complete original file.
function refineParts(buildings) {
  // Shift-and-add rolling fingerprint. The mask targets a split every
  // 512 bytes after the 256-byte minimum, with a 2 KiB upper bound.
  const table = Int32Array.from({length:256}, (_, i) =>
    Math.imul(i + 500001, 2654435769) ^ Math.imul(i*i + 101, 1013904223))
  const seen = new Map(), rows = []
  for (const building of buildings) {
    const row = []
    rows.push(row)
    for (const block of building.parts) {
      const bytes = block.part
      if ((block.uses > 1 && bytes.length >= 1024) || bytes.length < 512) {
        row.push({ bytes, block })
        continue
      }
      let start = 0, h = 0
      for (let i = 0; i < bytes.length; i++) {
        h = ((h << 1) + table[bytes[i]]) | 0
        if (i - start < 256 || ((h & 511) && i - start < 2048)) continue
        const part = bytes.subarray(start, i), sha = hash(part)
        let group = seen.get(sha)
        if (!group) seen.set(sha, group = [])
        group.push([row, row.length])
        row.push({ bytes: part, group })
        start = i
        h = 0
      }
      row.push({ bytes: bytes.subarray(start) })
    }
  }
  const candidates = []
  for (const row of rows) for (const [pos, {group}] of row.entries()) {
    if (!group || group.length < 2 || group.visited) continue
    group.visited = true
    let n = 1
    while (true) {
      const next = row[pos + n]?.group
      if (!next || next.visited || next.length !== group.length ||
          group.some(([r, j]) => r[j + n]?.group !== next)) break
      next.visited = true
      n++
    }
    const part = Buffer.concat(row.slice(pos, pos + n).map(item => item.bytes))
    candidates.push({group, n, part, saved:(group.length - 1) * part.length})
  }
  // Bound the number of additional files, the manifest and cold fetches.
  // Verify bytes on every selected occurrence before omitting any of them.
  const maxRanges = 240, maxExtra = 22
  let files = 0
  for (const { group, n, part } of candidates.sort((a,b) => b.saved - a.saved)) {
    if (files === maxRanges) break
    const uses = group.filter(([row]) => (row.extra ?? 0) < maxExtra)
    if ((uses.length - 1) * part.length < 900) continue
    const block = { part, uses: uses.length, range: true }
    // Identical repeats in one building are fetched once by restoreBlend.
    for (const row of new Set(uses.map(([row]) => row))) row.extra = (row.extra ?? 0) + 1
    for (const [row, j] of uses) {
      assert(Buffer.concat(row.slice(j, j+n).map(x => x.bytes)).equals(part))
      row[j].block = block
      for (let k = j + 1; k < j + n; k++) row[k].skip = true
    }
    files++
  }
  rows.forEach((row, i) => {
    buildings[i].parts = row.filter(x => !x.skip).map(x => x.block ?? { part: x.bytes, uses: 1 })
  })
}

export function packBlends(read, names, emit) {
  const dependencies = JSON.parse(read('dist/textures.json'))
  const keys = Object.keys(dependencies).sort()
  assert(keys.length && keys.every(k => /^B_\d+$/.test(k)))
  assert.deepEqual(names.filter(n => n.endsWith('.blend')).sort(), keys.map(k => k + '.blend').sort())
  const catalog = new Map()
  const buildings = keys.map(key => {
    const bytes = read('dist/buildings/' + key + '.blend')
    const parts = frames(bytes).map(part => {
      const sha = hash(part)
      if (!catalog.has(sha)) catalog.set(sha, { part, uses: 0 })
      const block = catalog.get(sha)
      assert(block.part.equals(part))
      block.uses++
      return block
    })
    return { key, parts, original: describe(bytes) }
  })
  refineParts(buildings)
  function asset(name, bytes, ext = 'bin') {
    assert(bytes.length > 0 && bytes.length <= 25 * 1024 ** 2, 'Invalid building asset size')
    const info = describe(bytes)
    const file = 'assets/' + name + '-' + info.sha256.slice(0, 20) + '.' + ext
    emit(file, bytes)
    return { file, ...info }
  }
  // A page contains verbatim byte ranges, packed by descending popularity.
  // Index v2 stores [destination, page, source, length] for these runs.
  // Keep large, whole Blender frames individually addressable.
  const shared = []
  const ranges = new Set()
  for (const { parts } of buildings) {
    for (const block of parts) if (block.range) ranges.add(block)
  }
  let page = [], used = 0
  function flush() {
    if (!used) return
    shared.push(asset('blend-frame', Buffer.concat(page, used)))
    page = []
    used = 0
  }
  for (const block of [...ranges].sort((a, b) => b.uses - a.uses)) {
    if (used + block.part.length > 64 * 1024) flush()
    block.index = shared.length
    block.start = used
    page.push(block.part)
    used += block.part.length
  }
  flush()
  function packBody(key, bytes) {
    const compressed = zstdCompressSync(bytes, {params: {
      [constants.ZSTD_c_compressionLevel]: 16,
      [constants.ZSTD_c_checksumFlag]: 1,
      [constants.ZSTD_c_nbWorkers]: 0,
    }})
    if (compressed.length + 128 >= bytes.length) return asset(key, bytes)
    return { ...asset(key, compressed), zstdLength: bytes.length, rawCRC32: crc32(bytes) }
  }
  const entries = {}
  for (const { key, parts, original } of buildings) {
    const chunks = [], inserts = []
    let offset = 0
    for (const block of parts) {
      if (block.range) {
        inserts.push([offset, block.index, block.start, block.part.length])
      } else if (block.uses > 1 && block.part.length >= 1024) {
        if (block.index == null) {
          block.index = shared.length
          shared.push(asset('blend-frame', block.part))
        }
        inserts.push([offset, block.index])
      } else chunks.push(block.part)
      offset += block.part.length
    }
    entries[key] = { original, inserts, body: chunks.length ? packBody(key, Buffer.concat(chunks)) : null }
  }
  const textures = {}
  for (const name of new Set(Object.values(dependencies).flat())) {
    assert(/^[A-Za-z0-9_-]+\.jpg$/.test(name))
    textures[name] = describe(read('pbr/' + name))
  }
  const manifest = { version: 2, shared, entries, textures }
  return asset('blend-index', Buffer.from(JSON.stringify(manifest)), 'json')
}

export function blendPlugin() {
  let base
  return {
    name: 'gc-blend-frames',
    apply: 'build',
    enforce: 'pre',
    configResolved(config) { base = config.base },
    load(id) {
      if (normalizePath(id) !== source) return
      const read = name => {
        const path = fileURLToPath(new URL(name, assets))
        this.addWatchFile(path)
        return readFileSync(path)
      }
      const names = readdirSync(new URL('dist/buildings/', assets))
      const index = packBlends(read, names, (fileName, bytes) =>
        this.emitFile({ type: 'asset', fileName, source: bytes }))
      return 'export default ' + JSON.stringify({ base, index })
    },
  }
}
