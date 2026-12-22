import { zipSync } from 'fflate'
import { decompress } from 'fzstd'
import { crc32 } from './walk/grid.js'

const limit = 25 * 1024 ** 2
function check(ok, message) {
  if (!ok) throw new Error('Blender download: ' + message)
}

function validSize(length) {
  check(Number.isSafeInteger(length) && length > 0 && length <= limit, 'invalid size')
}

export async function verifyBytes(info, bytes) {
  validSize(info.length)
  check(bytes instanceof Uint8Array && bytes.length === info.length, 'size mismatch')
  if (globalThis.crypto?.subtle) {
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
    const sha = Array.from(digest, n => n.toString(16).padStart(2, '0')).join('')
    check(sha === info.sha256, 'SHA-256 mismatch')
  } else {
    // Plain HTTP LAN previews may not expose Web Crypto. Never downgrade
    // integrity checks in a secure context.
    check(!globalThis.isSecureContext && crc32(bytes) === info.crc32, 'integrity check failed')
  }
  return bytes
}

// Vite's dev URLs have no build-time hash. Reject HTML fallback pages and
// truncated data before writing a file to the archive. These Blender exports
// use seekable Zstandard: the trailing table describes every compressed frame.
function verifyRaw(bytes, texture) {
  const n = bytes.length
  if (texture) {
    check(n >= 5 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff &&
      bytes[n-2] === 0xff && bytes[n-1] === 0xd9, 'invalid JPEG')
    return bytes
  }
  check(n >= 1024, 'short Blender file')
  const view = new DataView(bytes.buffer, bytes.byteOffset, n)
  const u32 = offset => view.getUint32(offset, true)
  check(u32(0) === 0xfd2fb528 && u32(n-4) === 0x8f92eab1, 'invalid Blender file')
  const count = u32(n-9)
  const stride = bytes[n-5] & 128 ? 12 : 8
  const table = n - 17 - stride * count
  check(count && table > 0 && u32(table) === 0x184d2a5e &&
    u32(table+4) === n-table-8, 'invalid seek table')
  let offset = 0
  for (let i = 0; i < count; i++) {
    const size = u32(table + 8 + i * stride)
    check(size > 4 && offset + size <= table && u32(offset) === 0xfd2fb528, 'invalid frame boundary')
    offset += size
  }
  check(offset === table, 'incomplete Blender file')
  return bytes
}

async function readResponse(res, info, texture) {
  check(res.ok && res.body, 'HTTP ' + res.status)
  check(!/^text\/html\b/i.test(res.headers.get('content-type') ?? ''), 'unexpected HTML')
  const max = info?.length ?? limit
  const bytes = info ? new Uint8Array(max) : null
  const chunks = []
  const reader = res.body.getReader()
  let cursor = 0
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    check(cursor + value.length <= max, 'oversized response')
    if (bytes) bytes.set(value, cursor)
    else chunks.push(value)
    cursor += value.length
  }
  if (bytes) {
    check(cursor === bytes.length, 'truncated response')
    return verifyBytes(info, bytes)
  }
  const raw = new Uint8Array(cursor)
  let offset = 0
  for (const chunk of chunks) {
    raw.set(chunk, offset)
    offset += chunk.length
  }
  return verifyRaw(raw, texture)
}

// Retry only the failing resource, bypassing the browser cache once. In
// particular a bad shared frame must not poison the next manual attempt.
export async function downloadBytes(url, info, { request = fetch, timeoutMs = 30000, signal, texture = false } = {}) {
  if (info) validSize(info.length)
  for (const cache of ['default', 'reload']) {
    check(!signal?.aborted, 'cancelled')
    const controller = new AbortController()
    const abort = () => controller.abort()
    signal?.addEventListener('abort', abort, { once: true })
    const timer = setTimeout(abort, timeoutMs)
    try {
      const res = await request(url, { cache, signal: controller.signal })
      return await readResponse(res, info, texture)
    } catch (error) {
      abort()
      if (signal?.aborted || cache === 'reload') throw error
    } finally {
      clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
    }
  }
}

export function parseIndex(bytes) {
  const data = JSON.parse(new TextDecoder().decode(bytes))
  check((data.version === 1 || data.version === 2) && Array.isArray(data.shared) && data.entries && data.textures, 'invalid index')
  return data
}

// Both index generations reconstruct the original seekable Blender file.
// V2 additionally supports slices from shared pages and compressed bodies.
export async function restoreBlend(index, key, read) {
  const entry = index.entries[key]
  check(/^B_\d+$/.test(key) && entry && Array.isArray(entry.inserts), 'unknown building')
  const { original, inserts, body } = entry
  validSize(original.length)
  const needed = new Map()
  let end = 0, sharedSize = 0
  for (const insert of inserts) {
    check(Array.isArray(insert) && (insert.length === 2 || (index.version === 2 && insert.length === 4)),
      'invalid frame descriptor')
    const [offset, id] = insert
    const part = index.shared[id]
    check(Number.isSafeInteger(id) && part && Number.isSafeInteger(offset) && offset >= end, 'invalid frame')
    validSize(part.length)
    const [, , start = 0, length = part.length] = insert
    validSize(length)
    check(Number.isSafeInteger(start) && start >= 0 && start + length <= part.length, 'slice outside frame')
    end = offset + length
    check(end <= original.length, 'frame outside file')
    needed.set(id, part)
    sharedSize += length
  }
  const compressed = body && Object.hasOwn(body, 'zstdLength')
  if (body) validSize(body.length)
  if (compressed) {
    check(index.version === 2, 'invalid compressed body')
    validSize(body.zstdLength)
  }
  const size = compressed ? body.zstdLength : (body?.length ?? 0)
  check(size + sharedSize === original.length, 'incomplete parts')
  const [encoded, ...frames] = await Promise.all([
    body ? read(body) : new Uint8Array(), ...Array.from(needed.values(), info => read(info)),
  ])
  const unique = compressed ? decompress(encoded, new Uint8Array(size)) : encoded
  check(unique.length === size && (!compressed || crc32(unique) === body.rawCRC32), 'invalid decoded body')
  const byId = new Map(Array.from(needed.keys(), (id, i) => [id, frames[i]]))
  const bytes = new Uint8Array(original.length)
  let cursor = 0, input = 0
  for (const [offset, id, start = 0, length = index.shared[id].length] of inserts) {
    bytes.set(unique.subarray(input, input + offset - cursor), cursor)
    input += offset - cursor
    bytes.set(byId.get(id).subarray(start, start + length), offset)
    cursor = offset + length
  }
  bytes.set(unique.subarray(input), cursor)
  return verifyBytes(original, bytes)
}

export async function buildingZip(key, label, source, textureNames, textureURL, options) {
  check(/^B_\d+$/.test(key) && label && !/[\\/\0]/.test(label), 'invalid building')
  const group = new AbortController()
  const network = { ...options, signal: group.signal }
  const fetchAsset = info => {
    check(/^assets\/[A-Za-z0-9_-]+\.(bin|json)$/.test(info.file), 'invalid path')
    return downloadBytes(source.base + info.file, info, network)
  }
  const index = source.index ? parseIndex(await fetchAsset(source.index)) : null
  check(index ? index.entries[key] : source.raw[key], 'missing building')
  const urls = textureNames.map(name => {
    check(/^[A-Za-z0-9_-]+\.jpg$/.test(name) && (!index || index.textures[name]), 'unknown texture')
    const url = textureURL(name)
    check(url, 'missing texture ' + name)
    return url
  })
  try {
    // Do not start up to 23 material transfers for an invalid building.
    const bytes = await (index ? restoreBlend(index, key, fetchAsset) :
      downloadBytes(source.raw[key], null, network))
    const maps = []
    let next = 0
    async function materialWorker() {
      while (!group.signal.aborted && next < urls.length) {
        const i = next++
        maps[i] = await downloadBytes(urls[i], index?.textures[textureNames[i]], { ...network, texture: true })
      }
    }
    await Promise.all(Array.from({ length: Math.min(4, urls.length) }, materialWorker))
    const files = { [label + '.blend']: bytes }
    textureNames.forEach((name, i) => { files['pbr/' + name] = maps[i] })
    return zipSync(files, { level: 0 })
  } catch (error) {
    group.abort()
    throw error
  }
}

// The inspector reuses one button for every building. Let previously requested
// ZIPs finish under their own names, but only update the current selection.
export function bindBuildingDownload(button, download, report = console.error) {
  const ready = button.textContent
  const pending = new Set()
  let selected
  function render(failed = false) {
    button.hidden = !selected
    button.disabled = pending.has(selected?.key)
    button.textContent = button.disabled ? '재질을 묶는 중…' : failed ? '다운로드 다시 시도' : ready
  }
  button.onclick = async () => {
    if (!selected || pending.has(selected.key)) return
    const { key, label } = selected
    pending.add(key)
    render()
    let failed = false
    try {
      await download(key, label)
    } catch (error) {
      failed = true
      report(error)
    } finally {
      pending.delete(key)
      if (selected?.key === key) render(failed)
    }
  }
  return (key, label) => {
    selected = key ? { key, label } : null
    render()
  }
}
