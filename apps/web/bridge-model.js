// One instance shared by the map and pedestrian cameras. The model is a
// non-navigable estimate. Materials and geometry are private to this group.
import * as T from 'three'
import {planDetails,checkHash,unpackBridge} from './bridge-stream.js'

function decoder(manifest){
  let worker,fail,timer
  let fallback=typeof Worker==='undefined'
  function stop(){
    clearTimeout(timer)
    worker?.terminate()
    worker=null
    fail?.(new DOMException('Bridge decoder stopped','AbortError'))
    fail=null
  }
  async function unpack(id,bytes){
    clearTimeout(timer)
    if(!fallback&&!worker){
      try{worker=new Worker(new URL('./bridge-worker.js',import.meta.url),{type:'module'})}
      catch{fallback=true}
    }
    if(!worker)return unpackBridge(manifest,id,bytes)
    // One message in flight. Retain the small encoded buffer so a blocked
    // worker can fall back to the same audited decoder on the main thread.
    return new Promise((resolve,reject)=>{
      fail=reject
      worker.onmessage=({data})=>{
        fail=null
        timer=setTimeout(stop,12000)
        if(data.error)reject(Error(data.error))
        else resolve(data.batches)
      }
      worker.onerror=e=>{
        e.preventDefault()
        fail=null
        stop()
        fallback=true
        unpackBridge(manifest,id,bytes).then(resolve,reject)
      }
      worker.postMessage({id,bytes,manifest})
    })
  }
  return {unpack,stop}
}

const noPick=()=>{}
function release(group){
  group.removeFromParent()
  for(const child of group.children)child.geometry.dispose()
  group.clear()
}

export async function loadBridge({invalidate=()=>{},onProgress=()=>{},onError=console.warn,
    signal,request=fetch,manifestUrl,manifestSHA256}={}){
  const source=manifestUrl?{url:manifestUrl,sha256:manifestSHA256}:(await import('virtual:gc-bridge')).default
  const url=new URL(source.url,globalThis.location?.href)
  const cancelled=new DOMException('Bridge download cancelled','AbortError')
  const group=new T.Group()
  group.name='Galhyeon_A1_A2'
  group.userData={bridge:true,estimate:true,applied:false,approved:false,notNavigable:true}
  group.raycast=noPick
  const mats=new Map(),resident=new Map(),failed=new Set()
  let manifest,codec,base,cancelDownload,wanted=[],loading=null,disposed=false,changed=false
  const limit=globalThis.navigator?.deviceMemory<=4||globalThis.navigator?.hardwareConcurrency<=4?3:5
  function dispose(){
    if(disposed)return
    disposed=true
    cancelDownload?.()
    signal?.removeEventListener('abort',dispose)
    codec?.stop()
    for(const section of [...group.children])release(section)
    for(const mat of mats.values())mat.dispose()
    mats.clear()
    resident.clear()
    failed.clear()
    group.removeFromParent()
    wanted=[]
  }
  const alive=()=>{
    if(disposed)throw new DOMException('Bridge load cancelled','AbortError')
  }
  async function download(resource){
    alive()
    // Downloads are serial. A fresh deadline covers both headers and body,
    // even if a custom request or response stream ignores AbortSignal.
    const transfer=new AbortController()
    const stopped=new Promise((_,reject)=>{
      cancelDownload=(reason=cancelled)=>{
        reject(reason)
        transfer.abort(reason)
      }
    })
    const timer=setTimeout(cancelDownload,30_000,new DOMException('Bridge download timed out','TimeoutError'))
    try{
      const response=await Promise.race([request(resource.href,{signal:transfer.signal,cache:'force-cache'}),stopped])
      if(!response.ok)throw Error('Bridge HTTP '+response.status)
      const bytes=await Promise.race([response.arrayBuffer(),stopped])
      alive()
      return bytes
    }finally{
      clearTimeout(timer)
      cancelDownload=null
    }
  }
  function material(i){
    if(!mats.has(i)){
      const {rgba,rough,metal}=manifest.materials[i]
      const mat=new T.MeshStandardMaterial({
        color:new T.Color(...rgba.slice(0,3)),roughness:rough,metalness:metal,
        transparent:rgba[3]<1,depthWrite:rgba[3]===1,opacity:rgba[3],
        flatShading:true,side:T.DoubleSide
      })
      mat.forceSinglePass=true
      mat.name='Galhyeon_'+i
      mats.set(i,mat)
    }
    return mats.get(i)
  }
  async function section(id){
    const file=manifest.files.find(f=>f.id===id)
    if(!file||!/^assets\/bridge-[a-f0-9]{16}\.bin$/.test(file.file))throw Error('Unknown bridge data '+id)
    const bytes=await download(new URL(file.file.slice(7),url))
    if(id!=='base'&&!wanted.includes(id))return
    if(id==='base')onProgress(50)
    const batches=await codec.unpack(id,bytes)
    alive()
    if(id!=='base'&&!wanted.includes(id))return
    const result=new T.Group()
    const detail=id!=='base'
    result.name='Galhyeon_'+id
    result.raycast=noPick
    let triangles=0
    for(const {positions,indices,category,zone,mat}of batches){
      const geometry=new T.BufferGeometry()
      geometry.setAttribute('position',new T.BufferAttribute(positions,3))
      geometry.setIndex(new T.BufferAttribute(indices,1))
      const mesh=new T.Mesh(geometry,material(mat))
      mesh.name=result.name+'_'+zone+'_'+category+'_'+mat
      mesh.userData={bridge:true,detail,zone,category,estimate:true,notNavigable:true}
      mesh.raycast=noPick
      mesh.receiveShadow=!detail
      mesh.castShadow=!detail&&!mesh.material.transparent
      result.add(mesh)
      triangles+=indices.length/3
    }
    result.userData={bridge:true,detail,triangles}
    return result
  }

  async function pump(){
    if(loading||disposed)return
    const id=wanted.find(k=>!resident.has(k)&&!failed.has(k))
    if(!id)return
    loading=id
    try{
      const item=await section(id)
      if(item){
        if(disposed||!wanted.includes(id))release(item)
        else{
          group.add(item)
          resident.set(id,item)
          changed=true
          invalidate()
        }
      }
    }catch(error){
      if(!disposed&&wanted.includes(id)&&error!==cancelled){failed.add(id);onError(error)}
    }finally{
      loading=null
      if(!disposed)void pump()
    }
  }
  const focus=new T.Vector3()
  function update(camera,target){
    if(disposed)return false
    let eye=camera.position,mapWidth=0
    if(camera.isOrthographicCamera){
      mapWidth=Math.abs(camera.right-camera.left)/camera.zoom
      if(target)eye=target
      else{
        camera.getWorldDirection(focus)
        eye=focus.multiplyScalar(-camera.position.y/Math.min(-.001,focus.y)).add(camera.position)
      }
    }
    wanted=group.visible?planDetails(manifest.zones,eye,{mapWidth,limit,resident:resident.keys()}):[]
    if(loading&&!wanted.includes(loading))cancelDownload?.()
    for(const id of failed)if(!wanted.includes(id))failed.delete(id)
    for(const [id,item]of resident){
      if(wanted.includes(id))continue
      release(item)
      resident.delete(id)
      changed=true
    }
    void pump()
    const result=changed
    changed=false
    return result
  }
  function stats(){
    const fine=[...resident.values()].reduce((n,c)=>n+c.userData.triangles,0)
    return {visible:group.visible&&!disposed,disposed,coarse:disposed?0:manifest.coarse,
      triangles:(disposed?0:manifest.coarse)+fine,detailTriangles:fine,details:[...resident.keys()],
      pending:wanted.filter(id=>!resident.has(id)&&!failed.has(id)),loading,limit,errors:[...failed]}
  }
  signal?.addEventListener('abort',dispose,{once:true})
  try{
    if(signal?.aborted)dispose()
    onProgress(0)
    const bytes=await download(url)
    await checkHash(bytes,source.sha256)
    alive()
    manifest=JSON.parse(new TextDecoder().decode(bytes))
    if(manifest.format!==1||!manifest.estimate||manifest.approved||manifest.applied||
      manifest.zones.length!==31||manifest.files.length>32)throw Error('Unexpected bridge manifest')
    group.userData.source=manifest.source
    codec=decoder(manifest)
    onProgress(10)
    base=await section('base')
    alive()
    if(base.userData.triangles!==manifest.coarse)throw Error('Bridge triangle count mismatch')
    group.add(base)
    onProgress(100)
    return {group,update,stats,dispose}
  }catch(error){
    dispose()
    throw error
  }
}
