import { gunzipSync } from 'fflate'

// Web Crypto is unavailable on plain HTTP LAN previews. Check the original
// bytes against the build-time gzip CRC in that case, including for raw files.
export function crc32(bytes) {
  const table = new Uint32Array(256)
  for (let i = 0; i < 256; i++) {
    let c = i
    for (let bit = 0; bit < 8; bit++) c = (c >>> 1) ^ ((c & 1) ? 0xedb88320 : 0)
    table[i] = c
  }
  let c = -1
  for (const byte of bytes) c = (c >>> 8) ^ table[(c ^ byte) & 255]
  return (c ^ -1) >>> 0
}

async function verifyDigest(bytes, expected, label) {
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
  if (Array.from(hash, x => x.toString(16).padStart(2, '0')).join('') !== expected)
    throw new Error(label + ' SHA-256 mismatch')
}

async function decodeBinary(bytes, asset, unpack) {
  const label = asset.label ?? 'walking grid'
  // Legacy raw grids start with a zero border. Only unpack gzip magic.
  let raw = bytes
  if (unpack) {
    if (bytes.length !== asset.encodedLength) throw new Error('Wrong packed ' + label + ' length')
    if (globalThis.crypto?.subtle) await verifyDigest(bytes, asset.encodedSHA256, 'Packed ' + label)
    raw = unpack(bytes, asset)
  } else if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
    if (bytes.length !== asset.encodedLength) throw new Error('Wrong packed ' + (asset.label ?? 'grid') + ' length')
    const trailer = new DataView(bytes.buffer, bytes.byteOffset + bytes.length - 8)
    if (trailer.getUint32(0, true) !== asset.crc32 || trailer.getUint32(4, true) !== asset.length)
      throw new Error('Invalid ' + label + ' gzip trailer')
    // Do not size allocations from the response. The spare byte detects
    // overlong output even when the inflater runs out of destination space.
    raw = gunzipSync(bytes, { out: new Uint8Array(asset.length + 1) })
  }
  if (raw.length !== asset.length) throw new Error('Wrong ' + label + ' length')
  if (globalThis.crypto?.subtle) {
    await verifyDigest(raw, asset.sha256, label)
  } else if (crc32(raw) !== asset.crc32) throw new Error(label + ' CRC mismatch')
  return raw
}

export async function loadGrid(asset, [west, south, east, north], options) {
  if (asset.length !== (east - west) * (north - south)) throw new Error('Wrong walking grid bounds')
  return loadBinary(asset, options)
}

export async function loadBinary(asset, { request = fetch, timeoutMs = 20000, signal, unpack } = {}) {
  const label = asset.label ?? 'walking grid'
  for (const cache of ['default', 'reload']) {
    signal?.throwIfAborted()
    const controller = new AbortController()
    const abort = () => controller.abort()
    signal?.addEventListener('abort', abort, {once:true})
    const timer = setTimeout(abort, timeoutMs)
    try {
      const response = await request(asset.url, { signal: controller.signal, cache })
      if (!response.ok || !response.body) throw new Error(label + ' HTTP ' + response.status)
      if (Number(response.headers.get('content-length')) > Math.max(asset.length, asset.encodedLength))
        throw new Error('Oversized ' + label)
      const bytes = new Uint8Array(await response.arrayBuffer())
      const raw = await decodeBinary(bytes, asset, unpack)
      signal?.throwIfAborted()
      return raw
    } catch (error) {
      controller.abort()
      if (cache === 'reload') throw error
    } finally {
      clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
    }
  }
}
