import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { packGrid, walkGridPlugin } from '../walk-grid-plugin.mjs'
import { loadGrid } from './grid.js'

const raw = readFileSync(new URL('../../../packages/assets/walk-grid.bin', import.meta.url))
const { bounds } = JSON.parse(readFileSync(new URL('../../../packages/assets/walk.json', import.meta.url)))
const hash = data => createHash('sha256').update(data).digest('hex')

// Exercise both Vite paths in memory without building the city or writing dist.
async function pluginRun(command) {
  const plugin = walkGridPlugin()
  plugin.configResolved({ command, base: '/' })
  let serve
  if (command === 'serve') plugin.configureServer({ middlewares: { use(fn) { serve = fn } } })
  const emitted = []
  const context = { addWatchFile(file) { assert.ok(file.endsWith('/walk-grid.bin')) }, emitFile(asset) { emitted.push(asset) } }
  const code = plugin.load.call(context, plugin.resolveId('virtual:gc-walk-grid'))
  const { default: asset } = await import('data:text/javascript,' + encodeURIComponent(code))
  return { emitted, asset, serve }
}
const { emitted, asset } = await pluginRun('build')
assert.equal(emitted.length, 1)
const [{ fileName, source: packed }] = emitted
assert.equal(fileName, 'assets/walk-grid-' + hash(packed).slice(0, 16) + '.bin')
assert.equal(asset.url, '/' + fileName)
assert.equal(asset.sha256, hash(raw))
assert.ok(packed.length < raw.length)
assert.ok(gunzipSync(packed, { maxOutputLength: raw.length }).equals(raw))
const changed = Buffer.from(raw)
changed[changed.length >> 1] ^= 1
assert.notEqual(packGrid(changed).file, fileName)

const dev = await pluginRun('serve')
assert.deepEqual(dev.asset, asset)
assert.equal(dev.emitted.length, 0)
const headers = new Headers()
let body
dev.serve({ url: asset.url + '?dev', method: 'GET' }, {
  setHeader(key, value) { headers.set(key, value) }, end(bytes) { body = bytes },
}, assert.fail)
assert.ok(packed.equals(body))
assert.equal(headers.get('content-type'), 'application/octet-stream')
assert.equal(headers.get('content-encoding'), null)
assert.equal(Number(headers.get('content-length')), packed.length)
assert.equal(dev.serve({ url: '/assets/other.bin' }, {}, () => 'next'), 'next')

const load = bytes => loadGrid(asset, bounds, { request: () => new Response(bytes) })
assert.ok(raw.equals(await load(packed)))
assert.ok(raw.equals(await load(raw)))
await assert.rejects(load(changed), globalThis.crypto?.subtle ? /SHA-256 mismatch/ : /CRC mismatch/)
await assert.rejects(load(packed.subarray(0, -1)), /packed grid length/)
await assert.rejects(load(raw.subarray(1)), /walking grid length/)
const damaged = Buffer.from(packed)
damaged[damaged.length - 8] ^= 1
await assert.rejects(load(damaged), /gzip trailer/)
// A forged trailer must not let larger decompressed data through.
const overlong = packGrid(Buffer.concat([raw, Buffer.alloc(1)])).bytes
packed.copy(overlong, overlong.length - 8, packed.length - 8)
await assert.rejects(loadGrid({ ...asset, encodedLength: overlong.length }, bounds, {
  request: () => new Response(overlong),
}), /walking grid length/)
await assert.rejects(loadGrid(asset, [0, 0, 2, 2], { request: assert.fail }), /bounds/)

const attempts = []
const recovered = await loadGrid(asset, bounds, { request(url, { cache }) {
  assert.equal(url, asset.url)
  attempts.push(cache)
  return new Response(cache === 'default' ? changed : packed)
} })
assert.deepEqual(attempts, ['default', 'reload'])
assert.ok(raw.equals(recovered))
await assert.rejects(loadGrid(asset, bounds, { request: () => new Response(null, { status: 404 }) }), /HTTP 404/)
await assert.rejects(loadGrid(asset, bounds, { timeoutMs: 5, request: (_, { signal }) =>
  new Promise((_, reject) => signal.addEventListener('abort', () => reject(signal.reason))) }), { name: 'AbortError' })
console.log('Walking grid build/dev, legacy bytes and retries passed', packed.length, '/', raw.length, asset.sha256)
