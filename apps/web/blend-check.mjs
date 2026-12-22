// Exercise download, corruption, retry and the existing .blend + pbr/ ZIP
// layout without needing a web server, Blender, or a prior Vite build.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { crc32, gzipSync, zstdCompressSync } from 'node:zlib'
import { Readable } from 'node:stream'
import { checkArchive } from './check-sites-archive.mjs'
import { unzipSync } from 'fflate'
import { frames, packBlends } from './blend-plugin.mjs'
import { bindBuildingDownload, buildingZip, parseIndex, restoreBlend, downloadBytes } from './blend-download.js'
import { verifyBlends } from './verify-blends.mjs'

const shared = zstdCompressSync(Buffer.from(Array.from({length: 8192}, (_,i) => i * (i >>> 3) % 251)))
// A shifted byte run inside two different frames must round-trip with the
// same index format, including when a unique prefix changes length.
{
  let bits = 20261217
  const common = Buffer.alloc(32768)
  for (let i = 0; i < common.length; i++) {
    bits ^= bits << 13
    bits ^= bits >>> 17
    bits ^= bits << 5
    common[i] = bits & 255
  }
  const input = {'dist/textures.json': Buffer.from('{"B_1":[],"B_2":[]}')}
  for (const key of ['B_1','B_2']) {
    const prefix = key === 'B_1' ? 'one' : 'two-much-longer'
    input['dist/buildings/' + key + '.blend'] = zstdCompressSync(Buffer.concat([Buffer.from(prefix),common,Buffer.from(key)]))
  }
  const assets = new Map()
  const make = names => packBlends(path => input[path], names, (path, bytes) => assets.set(path, bytes))
  const manifest = make(['B_1.blend','B_2.blend'])
  assert.deepEqual(manifest, make(['B_2.blend','B_1.blend']))
  const index = parseIndex(assets.get(manifest.file))
  assert.ok(index.shared.length > 0 && index.shared.length <= 5)
  for (const key of ['B_1','B_2']) {
    const raw = input['dist/buildings/' + key + '.blend']
    assert.ok(index.entries[key].body.length < raw.length / 2)
    assert.ok(raw.equals(await restoreBlend(index, key, p => assets.get(p.file))))
    await assert.rejects(restoreBlend(index, key, p => {
      const part = Buffer.from(assets.get(p.file))
      if (p.file === index.shared[0].file) part[0] ^= 1
      return part
    }), /mismatch/)
  }
  const archive = () => Readable.from([gzipSync(Buffer.alloc(4096))])
  assert.deepEqual(await checkArchive(archive(),4096), {expandedBytes:4096, availableBytes:0})
  await assert.rejects(checkArchive(archive(),4095), /exceeds the upload limit/)
  await assert.rejects(checkArchive(Readable.from([Buffer.from('not gzip')])))
}
function testFrames(id) {
  const blocks = [shared, zstdCompressSync(Buffer.from(id)), shared]
  const table = Buffer.alloc(17 + blocks.length * 8)
  table.writeUInt32LE(0x184d2a5e)
  table.writeUInt32LE(table.length - 8, 4)
  blocks.forEach((b, i) => {
    table.writeUInt32LE(b.length, 8 + i * 8)
    table.writeUInt32LE(i === 1 ? id.length : 8192, 12 + i * 8)
  })
  table.writeUInt32LE(blocks.length, table.length - 9)
  table.writeUInt32LE(0x8f92eab1, table.length - 4)
  return [...blocks, table]
}
const model = id => Buffer.concat(testFrames(id))
const texture = Buffer.from([0xff,0xd8,0xff,0xe0,0x00,0x02,0xff,0xd9])
const originals = {
  'dist/buildings/B_1.blend': model('one'),
  'dist/buildings/B_2.blend': model('two'),
  'dist/textures.json': Buffer.from('{"B_1":["wall.jpg"],"B_2":[]}'),
  'pbr/wall.jpg': texture,
}
const files = new Map()
const index = packBlends(p => originals[p], ['B_2.blend','B_1.blend'], (file, bytes) => files.set(file, bytes))
const source = { index, base: '/' }
const lookup = info => files.get(info.file)
const data = parseIndex(lookup(index))
assert.equal(data.shared.length, 1)
assert.deepEqual(frames(model('one')), testFrames('one'))
assert.throws(() => frames(model('one').subarray(0,-1)))
assert.throws(() => frames(Buffer.alloc(7)))
const raw = model('one')
const entry = data.entries.B_1
assert(raw.equals(await restoreBlend(data, 'B_1', lookup)))
const bad = structuredClone(data)
bad.entries.B_1.inserts[0][0]++
await assert.rejects(restoreBlend(bad, 'B_1', lookup), /outside|invalid frame|mismatch/)
await assert.rejects(restoreBlend({ ...data, shared: [] }, 'B_1', lookup), /invalid frame/)
await assert.rejects(restoreBlend(data, 'B_3', lookup), /unknown building/)
await verifyBlends([...files.keys()], name => files.get(name), { compareOriginals:false })
await assert.rejects(verifyBlends([...files.keys()].filter(name=>name!==entry.body.file),
  name => files.get(name), { compareOriginals:false }))
const legacy = 'assets/B_1-hash.blend'
await verifyBlends([legacy], () => raw, { compareOriginals:false, ids:['B_1'] })

const calls = []
const label = 'B_1 창호 시험'
const zip = request => buildingZip('B_1', label, source, ['wall.jpg'], name=>name, { request })
await assert.rejects(buildingZip('B_1', '../wrong', source, [], () => null), /invalid building/)
await assert.rejects(buildingZip('B_1', label, source, ['wall.jpg'], () => null,
  { request: () => new Response(lookup(index)) }), /missing texture/)
const respond = name => name==='wall.jpg' ? texture : files.get(name.slice(1))
const broken = bytes => {
  const copy = Buffer.from(bytes)
  copy[0] ^= 1
  return copy
}
function inspect(bytes) {
  const archive = unzipSync(bytes)
  assert.deepEqual(Object.keys(archive), [label+'.blend','pbr/wall.jpg'])
  assert(raw.equals(archive[label+'.blend']))
  assert(texture.equals(archive['pbr/wall.jpg']))
}
// Keep v1 snapshots readable. Exercise v2 ranges independently of the packer's
// compression threshold, with two different slices from a single shared page.
{
  const assets = new Map()
  function store(name, bytes) {
    const file = 'assets/' + name
    assets.set(file, bytes)
    return { file, length: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex'), crc32: crc32(bytes) }
  }
  const read = info => assets.get(info.file)
  const legacyEntry = { original: entry.original, body: store('legacy.bin', raw.subarray(shared.length)), inserts: [[0, 0]] }
  const v1 = { version: 1, shared: [store('frame.bin', shared)], textures: {}, entries: { B_1: legacyEntry } }
  assert(raw.equals(await restoreBlend(parseIndex(Buffer.from(JSON.stringify(v1))), 'B_1', read)))

  const page = store('page.bin', Buffer.concat([Buffer.of(0), raw.subarray(-4), raw.subarray(0, 7)]))
  const rest = raw.subarray(7, -4)
  const body = { ...store('body.bin', zstdCompressSync(rest)), zstdLength: rest.length, rawCRC32: crc32(rest) }
  const inserts = [[0, 0, 5, 7], [raw.length - 4, 0, 1, 4]]
  const v2 = { version: 2, shared: [page], textures: data.textures, entries: { B_1: { original: entry.original, body, inserts } } }
  const packed = { base: '/', index: store('index.json', Buffer.from(JSON.stringify(v2))) }
  const retries = []
  inspect(await buildingZip('B_1', label, packed, ['wall.jpg'], name => name, {
    request(name, { cache }) {
      if (name === 'wall.jpg') return new Response(texture)
      const bytes = assets.get(name.slice(1))
      if (name !== '/' + page.file) return new Response(bytes)
      retries.push(cache)
      return new Response(cache === 'default' ? broken(bytes) : bytes)
    },
  }))
  assert.deepEqual(retries, ['default', 'reload'])
  const reject = (change, error, getPart = () => assert.fail('invalid metadata triggered I/O')) => {
    const copy = structuredClone(v2)
    change(copy.entries.B_1, copy)
    return assert.rejects(restoreBlend(copy, 'B_1', getPart), error)
  }
  await reject((_, index) => { index.version = 1 }, /frame descriptor/)
  await reject(e => { e.inserts[0][2]++ }, /outside frame/)
  await reject(e => { e.inserts[1][0] = 3 }, /invalid frame/)
  await reject(e => { e.body.zstdLength = 2 ** 28 }, /invalid size/)
  await reject(e => { e.body.rawCRC32 ^= 1 }, /decoded body/, read)
  await reject(e => { e.inserts[0][2]-- }, /mismatch/, read)
}
for (const url of ['/'+index.file, '/'+entry.body.file, '/'+data.shared[0].file, 'wall.jpg']) {
  calls.length = 0
  inspect(await zip((name,{cache}) => {
    calls.push([name,cache])
    const bytes = respond(name)
    return new Response(name===url && cache==='default' ? broken(bytes) : bytes)
  }))
  assert.equal(calls.length, 5)
  assert.deepEqual(calls.filter(([n])=>n===url), [[url,'default'],[url,'reload']])
  await assert.rejects(zip(name => new Response(name===url ? broken(respond(name)) : respond(name))), /mismatch/)
}
for (const badResponse of [new Uint8Array(0), Buffer.concat([lookup(index), texture]), null]) {
  await assert.rejects(downloadBytes('/index', index, {
    request: () => badResponse ? new Response(badResponse) : new Response(null, {status:404}),
  }))
}
await assert.rejects(downloadBytes('/index', index, { timeoutMs:1, request: (_, {signal}) =>
  new Promise((_, reject) => signal.addEventListener('abort', () => reject(Error('timeout')))) }), /timeout/)
const dev = {raw:{B_1:'original.blend'}}
const rawZip = request => buildingZip('B_1', label, dev, ['wall.jpg'], name=>name, {request})
const html = Buffer.from('<!doctype html>' + ' '.repeat(2000))
const malformed = Buffer.from(raw)
malformed.writeUInt32LE(0xffff, malformed.length - 9)
for (const invalid of [html, Buffer.alloc(5), broken(raw), raw.subarray(0,-1), malformed]) {
  const attempts = []
  await assert.rejects(rawZip((name,{cache}) => {
    attempts.push([name,cache])
    return new Response(invalid, {headers:{'content-type':'application/octet-stream'}})
  }), /Blender download/)
  assert.deepEqual(attempts, [['original.blend','default'],['original.blend','reload']])
}
await assert.rejects(rawZip(() => new Response(raw, {headers:{'content-type':'text/html'}})), /HTML/)
await assert.rejects(rawZip(name => new Response(name==='original.blend' ? raw : html)), /JPEG/)
inspect(await rawZip((name,{cache}) => new Response(cache==='default' ? html :
  name==='original.blend' ? raw : texture)))

// A corrupt body must never start a texture transfer. A sibling waiting for
// headers must stop immediately instead of reloading after the group abort.
function stall(signal, stopped) {
  return new Promise((_, reject) => signal.addEventListener('abort', () => {
    stopped()
    reject(Error('aborted'))
  }, {once:true}))
}
let aborted = 0, materialCalls = 0, frameCalls = 0
await assert.rejects(zip((name,{signal}) => {
  if (name === '/'+entry.body.file) return new Response(broken(respond(name)))
  if (name === '/'+data.shared[0].file) {
    frameCalls++
    return stall(signal, () => aborted++)
  }
  if (name === 'wall.jpg') materialCalls++
  return new Response(respond(name))
}), /mismatch/)
assert.deepEqual([aborted, frameCalls, materialCalls],[1,1,0])
const many = Array.from({length:23}, (_,i) => 'map'+i+'.jpg')
const seen = []
aborted = 0
await assert.rejects(buildingZip('B_1', label, dev, many, name=>name, {
  request(name,{signal}) {
    if (name === 'original.blend') return new Response(raw)
    seen.push(name)
    return name === many[0] ? new Response(html) : stall(signal, () => aborted++)
  },
}), /JPEG/)
assert.equal(aborted,3)
assert.equal(seen.length,5)
assert.deepEqual([...new Set(seen)],many.slice(0,4))

// Late failure/success must not mutate a different building's button.
const title = 'Blender 파일과 재질 받기'
const button = {textContent:title}
const jobs = [], errors = []
const show = bindBuildingDownload(button, (key, name) =>
  new Promise((resolve,reject) => jobs.push({key,name,resolve,reject})), error=>errors.push(error))
show('B_1','첫 건물')
const first = button.onclick()
await button.onclick()
assert.equal(jobs.length,1)
show('B_2','둘째 건물')
assert.equal(button.disabled,false)
assert.equal(button.textContent,title)
const second = button.onclick()
assert.deepEqual(jobs.map(j=>[j.key,j.name]),[['B_1','첫 건물'],['B_2','둘째 건물']])
jobs[0].reject(Error('first failed'))
await first
assert.equal(button.disabled,true)
assert.equal(button.textContent,'재질을 묶는 중…')
jobs[1].reject(Error('second failed'))
await second
assert.equal(button.textContent,'다운로드 다시 시도')
show('B_1','첫 건물')
assert.equal(button.textContent,title)
const last = button.onclick()
show('B_2','둘째 건물')
show('B_1','첫 건물')
assert.equal(button.disabled,true)
show(null)
jobs[2].resolve()
await last
assert.equal(button.hidden,true)
assert.equal(errors.length,2)
console.log('Blender downloads passed: ZIP, raw signatures, selective retry, cancellation and selection changes')
