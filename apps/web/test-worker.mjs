// Run after pnpm build. This uses a local-only Workers server on OS-assigned
// ports and deploy --dry-run. It neither publishes nor needs an account.
import { spawn, execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { once } from 'node:events'
import { createInterface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import { readFile } from 'node:fs/promises'
import assert from 'node:assert/strict'
import { asset, verifyCity, verifyWalkGrid, verifyRapier, verifyMeshes, verifyDownloads, verifyMapBridge } from './verify-dist.mjs'

const cli = fileURLToPath(new URL('node_modules/wrangler/bin/wrangler.js', import.meta.url))
const options = {
  cwd: fileURLToPath(new URL('.', import.meta.url)),
  env: {
    ...process.env,
    WRANGLER_SEND_METRICS: 'false',
    CLOUDFLARE_CF_FETCH_ENABLED: 'false',
    WRANGLER_HIDE_BANNER: 'true',
    NO_COLOR: '1',
  },
}
const { stdout } = await promisify(execFile)(process.execPath, [cli, 'deploy', '--dry-run'], options)
console.log(stdout.trim())

const server = spawn(process.execPath, [cli, 'dev', '--local', '--ip', '127.0.0.1', '--port', '0',
  '--inspector-port', '0', '--show-interactive-dev-session=false'], { ...options, stdio: ['ignore', 'pipe', 'inherit'] })
const closed = once(server, 'close')
const lines = createInterface({ input: server.stdout })
try {
  const origin = await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error('Local Wrangler startup timed out')), 60_000)
    server.once('error', reject)
    server.once('close', code => {
      clearTimeout(timeout)
      reject(new Error('Wrangler stopped before startup: ' + code))
    })
    lines.on('line', line => {
      const match = line.match(/Ready on (http:\/\/127\.0\.0\.1:\d+)/)
      if (match) {
        clearTimeout(timeout)
        resolve(match[1])
      }
    })
  })
  async function get(path, mime) {
    const response = await fetch(origin + '/' + path, { redirect: 'manual', signal: AbortSignal.timeout(30_000) })
    assert.equal(response.status, 200, path)
    assert.match(response.headers.get('content-type') ?? '', mime, path)
    assert.equal(response.headers.get('x-content-type-options'), 'nosniff', path)
    if (path.startsWith('assets/')) assert.match(response.headers.get('cache-control') ?? '', /immutable/, path)
    return new Uint8Array(await response.arrayBuffer())
  }
  // The Galhyeon stream and the pavement below the viaduct use separate starts.
  for (const path of ['', '?walk=B_13192', '?building=B_12307&view=roof', '?walk=galhyeon', '?bridge=galhyeon', '?walk=bridge', '?walk=jebiul', '?walk=J14', '?walk=J27', 'survey', 'road-review','guide','seasons']) {
    const file = ['survey','road-review','guide','seasons'].includes(path) ? path+'.html' : 'index.html'
    const bytes = await get(path, /^text\/html/)
    assert.ok((await readFile(new URL('dist/' + file, import.meta.url))).equals(bytes), path)
  }
  for (const name of ['survey','galhyeon','guide','seasons','road-review']) {
    const redirect = await fetch(origin + '/' + name + '.html', { redirect: 'manual' })
    assert.ok([301, 302, 307, 308].includes(redirect.status))
    assert.equal(redirect.headers.get('location'), '/' + name)
  }
  await verifyMapBridge(path => get(path, path.endsWith('.js') ? /javascript/ :
    path.endsWith('.json') ? /application\/json/ : /application\/octet-stream/),
    await get('galhyeon', /^text\/html/))
  const missing = await fetch(origin + '/assets/missing.bin', { redirect: 'manual' })
  assert.equal(missing.status, 404)
  await get(asset('route-worker', '.js'), /javascript/)
  await verifyWalkGrid(path => get(path, /^application\/octet-stream/))
  await verifyRapier(path => get(path, /^application\/octet-stream/))
  await verifyMeshes(path => get(path, /^application\/octet-stream/))
  await get(asset('Zelkova', '.png'), /^image\/png/)
  await verifyCity(path => get(path, /^application\/octet-stream/))
  await verifyDownloads(path => get(path, path.endsWith('.json') ? /application\/json/ :
    path.endsWith('.jpg') ? /image\/jpeg/ : /application\/octet-stream/))
  console.log('Local Workers preview passed', origin)
} finally {
  lines.close()
  server.kill('SIGTERM')
  await closed
}
