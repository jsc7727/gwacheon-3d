// Pure JS runs on a LAN preview too, including browsers without a native
// Zstandard stream. Never let a frame header determine allocation size.
import {decompress} from 'fzstd'

const table=Uint32Array.from({length:256},(_,n)=>{
  for(let i=0;i<8;i++)n=(n>>>1)^((n&1)?0xedb88320:0)
  return n
})
function crc(bytes){
  let value=-1
  for(let i=0;i<bytes.length;i++)value=(value>>>8)^table[(value^bytes[i])&255]
  return (value^-1)>>>0
}

export function decodeCityPart(packed,part,target){
  // fzstd skips the frame checksum. Check both the exact wire bytes and
  // the decoded bytes against independently packed manifest fields.
  if(packed.length!==part.encodedLength || crc(packed)!==part.encodedCRC32)
    throw new Error('Compressed city integrity mismatch')
  const output=decompress(packed,target??new Uint8Array(part.length))
  if(output.length!==part.length || crc(output)!==part.crc32)
    throw new Error('Decoded city integrity mismatch')
  return output
}
