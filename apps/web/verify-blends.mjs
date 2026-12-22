// Verify actual packaged assets with the same reconstruction as the browser.
// "read" may be local, a Worker preview, or a byte-checked public snapshot.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { parseIndex, restoreBlend, verifyBytes } from './blend-download.js'

const original = name => readFile(new URL('../../packages/assets/' + name, import.meta.url))
const raw = /^assets\/(B_\d+)-[\w-]+\.blend$/
const packed = /^assets\/(?:B_\d+|blend-frame)-[a-f0-9]{20}\.bin$/
const indexFile = /^assets\/blend-index-[a-f0-9]{20}\.json$/
export const isBlendAsset = file => raw.test(file) || packed.test(file) || indexFile.test(file)

async function parallel(keys, job) {
  let i = 0
  async function next() {
    while (i < keys.length) await job(keys[i++])
  }
  await Promise.all(Array.from({ length: 4 }, next))
}

export async function verifyBlends(files, read, { ids, compareOriginals = true, verifyTextures = compareOriginals } = {}) {
  const sources = compareOriginals ? JSON.parse(await original('dist/textures.json')) : null
  const names = new Set(files.filter(isBlendAsset))
  const manifest = files.filter(name => indexFile.test(name))
  const legacy = new Map()
  for (const name of names) {
    const key = name.match(raw)?.[1]
    if (key) {
      assert(!legacy.has(key), 'Duplicate legacy download ' + key)
      legacy.set(key, name)
    }
  }
  assert(manifest.length === 1 && !legacy.size || !manifest.length && legacy.size === names.size && legacy.size,
    'Expected one complete Blender package')
  let index
  const frames = new Map()
  async function part(info) {
    if (frames.has(info.file)) return frames.get(info.file)
    return verifyBytes(info, await read(info.file))
  }
  if (manifest.length) {
    const bytes = await read(manifest[0])
    const hash = createHash('sha256').update(bytes).digest('hex')
    assert.equal(manifest[0], 'assets/blend-index-' + hash.slice(0, 20) + '.json')
    index = parseIndex(bytes)
    names.delete(manifest[0])
    const used = new Set()
    function consume(prefix, info) {
      assert.equal(info.file, 'assets/' + prefix + '-' + info.sha256.slice(0, 20) + '.bin')
      assert(names.delete(info.file), 'Missing or duplicate Blender asset ' + info.file)
    }
    for (const [key, entry] of Object.entries(index.entries)) {
      assert(/^B_\d+$/.test(key))
      if (entry.body) consume(key, entry.body)
      for (const [, id] of entry.inserts) {
        assert(Number.isSafeInteger(id) && index.shared[id], 'Missing frame ' + key)
        used.add(id)
      }
    }
    for (const info of index.shared) consume('blend-frame', info)
    assert.equal(used.size, index.shared.length)
    assert.equal(names.size, 0, 'Unreferenced Blender parts')
  }
  const keys = index ? Object.keys(index.entries) : [...legacy.keys()]
  assert(keys.length > 0)
  if (sources) assert.deepEqual(keys.sort(), Object.keys(sources).sort())
  const selected = ids ?? keys
  for (const key of selected) assert(keys.includes(key), key + ' not found')
  if (index) {
    const needed = new Set(selected.flatMap(key => index.entries[key].inserts.map(([, id]) => id)))
    await parallel([...needed], async id => {
      const info = index.shared[id]
      frames.set(info.file, await part(info))
    })
    if (sources || verifyTextures) {
      // A previous Sites version need not have the same texture dependencies
      // as the working tree. Check its own full PBR catalog during --all.
      const textures = new Set(sources ? selected.flatMap(key => sources[key]) : Object.keys(index.textures))
      if (sources && !ids) assert.deepEqual([...textures].sort(), Object.keys(index.textures).sort())
      await parallel([...textures], async name => {
        assert(/^[a-zA-Z0-9_-]+\.jpg$/.test(name))
        const choices = files.filter(f => f.startsWith('assets/' + name.slice(0, -4) + '-') && f.endsWith('.jpg'))
        assert.equal(choices.length, 1, 'Missing material ' + name)
        const texture = await verifyBytes(index.textures[name], await read(choices[0]))
        if (sources) assert((await original('pbr/' + name)).equals(texture), 'Material changed ' + name)
      })
    }
  }
  let total = 0
  await parallel(selected, async key => {
    const data = index ? await restoreBlend(index, key, part) : await read(legacy.get(key))
    if (sources) assert((await original('dist/buildings/' + key + '.blend')).equals(data), 'Model changed ' + key)
    total += data.length
  })
  console.log('Verified Blender downloads', { files: selected.length, shared: frames.size, bytes: total })
  return selected.length
}
