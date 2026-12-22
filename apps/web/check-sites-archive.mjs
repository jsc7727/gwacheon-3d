// Sites limits the expanded tar stream, including headers, padding and
// hosting metadata. A sum of dist file sizes undercounts that stream.
import assert from 'node:assert/strict'
import {createReadStream} from 'node:fs'
import {createGunzip} from 'node:zlib'
import {Writable} from 'node:stream'
import {pipeline} from 'node:stream/promises'
import {fileURLToPath} from 'node:url'

export const expandedLimit = 256 * 1024 ** 2
export async function checkArchive(input, maxBytes = expandedLimit) {
  let expandedBytes = 0
  await pipeline(input, createGunzip(), new Writable({
    write(data, encoding, done) {
      expandedBytes += data.length
      done(expandedBytes <= maxBytes ? null : new Error('Expanded Sites tar exceeds the upload limit'))
    }
  }))
  assert(expandedBytes > 0, 'Empty archive')
  return {expandedBytes, availableBytes: maxBytes - expandedBytes}
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  assert(process.argv[2], 'Pass the workflow helper archive path')
  console.log(JSON.stringify(await checkArchive(createReadStream(process.argv[2]))))
}
