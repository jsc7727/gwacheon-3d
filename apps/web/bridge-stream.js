// CPU-only helpers. Use Three's Y-up coordinates throughout (north = -Z).
import {gunzipSync} from 'fflate'
import {decode} from './studies/galhyeon-line/codec.js'

export function planDetails(zones,eye,{mapWidth=0,limit=5,resident=[]}={}){
  if(!eye||mapWidth>=185||limit<=0)return []
  const active=new Set(resident)
  const radius=mapWidth?Math.min(74,Math.max(26,mapWidth*.57)):60
  const near=[]
  for(const {id,min,max,fine} of zones){
    if(!fine)continue
    const dx=Math.max(0,min[0]-eye.x,eye.x-max[0])
    const dy=mapWidth?0:Math.max(0,min[1]-eye.y,eye.y-max[1])
    const dz=Math.max(0,min[2]-eye.z,eye.z-max[2])
    const score=Math.hypot(dx,dy,dz)-(active.has(id)?9:0)
    if(score<=radius)near.push({id,score})
  }
  return near.sort((a,b)=>a.score-b.score).slice(0,limit).map(a=>a.id)
}

export async function checkHash(bytes,expected){
  if(!globalThis.crypto?.subtle)return
  const digest=await globalThis.crypto.subtle.digest('SHA-256',bytes)
  const hex=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
  if(hex!==expected)throw Error('Bridge SHA-256 mismatch')
}

const crcTable=Uint32Array.from({length:256},(_,i)=>{
  for(let n=0;n<8;n++)i=(i>>>1)^(i&1?0xedb88320:0)
  return i
})

export async function unpackBridge(manifest,id,encoded){
  const file=manifest.files.find(f=>f.id===id)
  if(!file||encoded.byteLength!==file.encodedLength)throw Error('Incomplete bridge data '+id)
  await checkHash(encoded,file.encodedSHA256)
  const raw=gunzipSync(new Uint8Array(encoded),{out:new Uint8Array(file.length)})
  let crc=0xffffffff
  for(let i=0;i<raw.length;i++)crc=(crc>>>8)^crcTable[(crc^raw[i])&255]
  if(raw.byteLength!==file.length||((crc^-1)>>>0)!==file.crc32)throw Error('Bridge CRC mismatch '+id)
  await checkHash(raw,file.sha256)

  // Group opaque batches in short sectors to reduce draw calls without
  // defeating frustum culling. Transparent sheets retain their sort centres.
  const groups=new Map()
  let offset=0
  for(const chunk of manifest.chunks){
    if(id!=='base'&&chunk.id!==id)continue
    const station=chunk.id.startsWith('A1')?0:chunk.id.startsWith('A2')?13:Number(chunk.id.match(/^P(\d+)/)[1])
    for(const [category,mat,fine,n,count,stride] of chunk.parts){
      if(fine!==(id!=='base'))continue
      const zone=fine||manifest.materials[mat].rgba[3]<1?chunk.id:'sector'+Math.floor(station/4)
      const key=zone+'.'+mat+'.'+category
      if(!groups.has(key))groups.set(key,{zone,mat,category,n:0,count:0,blocks:[]})
      const group=groups.get(key)
      group.blocks.push({n,count,stride,offset})
      group.n+=n
      group.count+=count
      offset=Math.ceil((offset+n*12+count*stride)/4)*4
    }
  }
  if(offset!==raw.length||!groups.size)throw Error('Invalid bridge part table '+id)
  return Array.from(groups.values(),({zone,mat,category,n,count,blocks})=>{
    const positions=new Float32Array(n*3)
    const indices=n<65536?new Uint16Array(count):new Uint32Array(count)
    let v=0,i=0
    for(const b of blocks){
      positions.set(new Float32Array(decode(raw,b.offset,b.n,4,3).buffer),v*3)
      const ix=decode(raw,b.offset+b.n*12,b.count,b.stride,1)
      for(let j=0;j<ix.length;j++)indices[i++]=ix[j]+v
      v+=b.n
    }
    return {zone,mat,category,positions,indices}
  })
}
