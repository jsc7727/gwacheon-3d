import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { gzipSync } from 'node:zlib'

const source = fileURLToPath(new URL('../../packages/assets/walk-grid.bin', import.meta.url))
const id = 'virtual:gc-walk-grid'

// A gzip file served as ordinary binary data. No Content-Encoding or server
// rewrites are required. Hash the actual wire bytes for immutable asset URLs.
export function packBinary(raw, prefix) {
  const bytes = gzipSync(raw, { level: 9 })
  const hash = createHash('sha256').update(bytes).digest('hex').slice(0, 16)
  const file = 'assets/' + prefix + '-' + hash + '.bin'
  const info = {
    length: raw.length, encodedLength: bytes.length,
    crc32: bytes.readUInt32LE(bytes.length - 8),
    sha256: createHash('sha256').update(raw).digest('hex'),
  }
  return { file, bytes, info }
}

export const packGrid = raw => packBinary(raw, 'walk-grid')

export function walkGridPlugin() {
  let current, base, dev
  return {
    name: 'gc-walk-grid',
    configResolved(config) {
      base = config.base
      dev = config.command === 'serve'
    },
    resolveId(name) {
      if (name === id) return '\0' + id
    },
    load(name) {
      if (name !== '\0' + id) return
      this.addWatchFile(source)
      current = packGrid(readFileSync(source))
      const { file, bytes, info } = current
      if (!dev) this.emitFile({ type: 'asset', fileName: file, source: bytes })
      return 'export default ' + JSON.stringify({ ...info, url: base + file })
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!current || req.url.split('?')[0] !== base + current.file) return next()
        res.setHeader('Content-Type', 'application/octet-stream')
        res.setHeader('Content-Length', current.bytes.byteLength)
        res.setHeader('Cache-Control', 'no-cache')
        res.end(req.method === 'HEAD' ? undefined : current.bytes)
      })
    },
    handleHotUpdate({ file, server }) {
      if (file !== source) return
      const mod = server.moduleGraph.getModuleById('\0' + id)
      if (mod) server.moduleGraph.invalidateModule(mod)
      server.ws.send({ type: 'full-reload' })
      return []
    },
  }
}
