// Exercise the real production transform without writing a dist directory.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { gunzipSync } from 'node:zlib'
import { build } from 'vite'
import { rapierPlugin } from '../rapier-plugin.mjs'
import { simulation as inline } from './simulation.js'

const raw = readFileSync(new URL('rapier_wasm2d_bg.wasm', import.meta.resolve('@dimforge/rapier2d-compat')))
const plugin = rapierPlugin()
assert.equal(plugin.apply, 'build')
const { output } = await build({
  configFile: false, publicDir: false, logLevel: 'silent', plugins: [plugin],
  build: {
    write: false,
    rollupOptions: {
      input: fileURLToPath(new URL('./simulation.js', import.meta.url)),
      preserveEntrySignatures: 'strict',
    },
  },
})
const chunk = output.find(f => f.type === 'chunk' && f.isEntry)
const packed = output.find(f => f.type === 'asset' && f.fileName.startsWith('assets/rapier2d-'))
assert.ok(packed, 'Check whether the installed Rapier package still supports the asset split')
assert.ok(!chunk.code.includes(raw.toString('base64')))
assert.ok(raw.equals(gunzipSync(packed.source, { maxOutputLength: raw.length })))
const moduleURL = 'data:text/javascript;base64,' + Buffer.from(chunk.code).toString('base64')
const { simulation } = await import(moduleURL)
const map = { walls: [[0, 0, 10, 0, 10, 2, 0, 2, 0, 0]], poles: [], bounds: [-30, -30, 30, 30] }
const floor = () => 0
const original = globalThis.fetch
const calls = []
try {
  const bad = Buffer.from(raw)
  bad[bad.length - 1] ^= 1
  globalThis.fetch = async (url, {cache}) => {
    assert.equal(url, '/' + packed.fileName)
    calls.push(cache)
    if (calls.length <= 2) return new Response(bad)
    if (calls.length === 3) return new Response(packed.source.subarray(0, -1))
    if (calls.length === 4) return new Response(packed.source)
    throw new Error('Unexpected fetch after successful initialization')
  }
  await assert.rejects(simulation(map, floor), /SHA-256 mismatch|CRC mismatch/)
  // Retrying the same module after a failed init must work. Concurrent
  // callers share the retried request and can then create independent worlds.
  const [first, second] = await Promise.all([simulation(map, floor), simulation(map, floor)])
  assert.notEqual(first.state, second.state)
  second.free()
  const reference = await inline(map, floor)
  for (const sim of [first, reference]) {
    sim.place([5, -3, 0])
    assert.ok(sim.jump())
    for (let i = 0; i < 120; i++) sim.move(1/60, 1, .1, true)
    assert.ok(sim.state.grounded && sim.state.y < -.3)
    sim.free()
  }
  assert.deepEqual(first.state, reference.state)
  const cached = await simulation(map, floor)
  cached.free()
  assert.deepEqual(calls, ['default', 'reload', 'default', 'reload'])
} finally {
  globalThis.fetch = original
}
console.log('Verified Rapier binary, retries, concurrent init, cached reuse and identical walking physics')
