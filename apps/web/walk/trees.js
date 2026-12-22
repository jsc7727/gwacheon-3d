import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import distantTree from '@gc/assets/Zelkova.png?url'
import tree from '@gc/assets/Zelkova.glb?url'
import {loadMesh} from '../mesh-loader.js'
import {woodland} from './woodland.js'
import {treeInstances} from './tree-instances.js'
import {treeSeason} from './tree-season.js'
import {stemGeometry,streetBark} from './street-bark.js'

// The low-detail map remains in the master file. Substitute the Blender
// tree at the same trunk coordinates only in street mode.
export async function streetTrees(scene,objects,map,ground,buildings,climate){
  const trees=await prepareStreetTrees(objects,map,ground,buildings,climate)
  try{
    return trees.attach(scene)
  }catch(error){
    trees.dispose()
    throw error
  }
}

// Build all three levels off-scene. Only resources created by these two
// loaders and the private instance batches belong to this preparation.
export async function prepareStreetTrees(objects,map,ground,buildings,climate){
  const owned=new Set()
  function keep(resource){
    owned.add(resource)
    return resource
  }
  function release(){
    for(const resource of owned)resource.dispose()
    owned.clear()
  }
  const [model,image,terrain]=await Promise.allSettled([
    loadMesh(new GLTFLoader(),tree),new T.TextureLoader().loadAsync(distantTree),ground
  ])
  try{
    // If just one request failed, release the successful sibling too.
    if(image.status==='fulfilled')keep(image.value)
    if(model.status==='rejected')throw model.reason
    const library=model.value.scene
    library.traverse(mesh=>{
      if(mesh.geometry)keep(mesh.geometry)
      if(mesh.material)for(const mat of [mesh.material].flat())keep(mat)
    })
    if(image.status==='rejected')throw image.reason
    if(terrain.status==='rejected')throw terrain.reason
    return await batches(library,image.value,objects,map,terrain.value,buildings,climate,keep,release)
  }catch(error){
    release()
    throw error
  }
}

async function batches(library,leaves,objects,map,ground,buildings,climate,keep,release){
  for(const name of ['TreeNear','TreeFar']){
    if(!library.getObjectByName(name)?.isMesh)throw Error('Missing Zelkova mesh '+name)
  }
  let deadline=performance.now()+3
  async function yieldToMap(){
    if(globalThis.scheduler?.yield)await globalThis.scheduler.yield()
    else await new Promise(resolve=>setTimeout(resolve,0))
    deadline=performance.now()+3
  }
  const season=treeSeason(climate)
  const wind={value:globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches?-1:0}
  leaves.colorSpace=T.SRGBColorSpace
  const originalTrees=[],grove=[],canopies=[]
  for(const obj of objects.values()){
    if(obj.userData.layer==='Trees')originalTrees.push(obj)
    if(obj.userData.layer==='Grove')grove.push(obj)
    if(obj.userData.layer==='Canopy')canopies.push(obj)
  }
  const sites=[]
  for(const [x,y,r] of map.poles){
    if(r!==.19)continue
    const scale=(6.33+.85*Math.sin(x*3.14+y*1.82))/7.169
    sites.push({x,y,z:ground(x,y)-.08,scale})
    if(sites.length%128===0&&performance.now()>=deadline)await yieldToMap()
  }
  const planters=new Map()
  // Keep the existing planter beds, shrubs and rails. Derive the trunks
  // from the lowest ring of each tree in the exported planting batch.
  for(const obj of objects.values()){
    if(obj.userData.layer!=='Planting'||obj.material.name!=='Bark')continue
    const {index,attributes:{position}}=obj.geometry
    for(const id of ['B_13192','B_12873']){
      const range=obj.userData.ranges[id]
      if(!range)continue
      const bottom=buildings[id].groundM-map.datumM+(id==='B_13192'?.62:0)
      const clusters=[]
      for(let i=range[0];i<range[0]+range[1];i++){
        const j=index.getX(i)
        if(position.getY(j)>bottom-.22)continue
        const x=position.getX(j),y=-position.getZ(j)
        if(!clusters.some(p=>Math.hypot(x-p.x,y-p.y)<.6))clusters.push({x,y})
      }
      if(clusters.length!==6)continue
      for(const {x,y} of clusters)sites.push({x,y,z:bottom-.12,scale:.83+.051*Math.sin(x+y)})
      planters.set(id,bottom)
    }
  }
  function instance(name,max){
    const mesh=library.getObjectByName(name)
    const tinted=keep(season(mesh.material))
    const detail=name==='TreeNear'&&tinted!==mesh.material
    const geometry=detail?keep(stemGeometry(mesh.geometry)):mesh.geometry
    const material=geometry===mesh.geometry?tinted:keep(streetBark(tinted,wind))
    const group=keep(new T.InstancedMesh(geometry,material,max))
    group.name=name
    group.castShadow=group.receiveShadow=true
    group.frustumCulled=false
    group.visible=false
    group.instanceMatrix.setUsage(T.DynamicDrawUsage)
    return group
  }
  // A single exported canopy has up to ~1,500 crowns. Project 128 at
  // a time, using read-only views of the same 20-triangle crown records.
  // Still replace the original only if every crown in the batch passed.
  for(const canopy of canopies){
    const {index,attributes}=canopy.geometry
    const stride=60,chunk=128*stride
    if(!index?.count||index.count%stride)continue
    const first=sites.length
    for(let offset=0;offset<index.count;offset+=chunk){
      if(performance.now()>=deadline)await yieldToMap()
      const slice=new T.BufferAttribute(index.array.subarray(offset,offset+chunk),1)
      const view={userData:canopy.userData,position:canopy.position,geometry:{index:slice,attributes}}
      const forest=woodland([view],ground)
      if(!forest.originals.length)break
      sites.push(...forest.sites)
    }
    if(sites.length-first===index.count/stride)originalTrees.push(canopy)
    else sites.length=first
  }
  // A garden site includes the final root Z, including the 8 cm sink.
  // Leave the entire proxy group visible if stale asset versions disagree.
  const garden=map.gardenTrees||[]
  const trunks=grove.find(obj=>obj.material.name==='Bark')
  if(garden.length && trunks?.geometry.index?.count===30*garden.length){
    originalTrees.push(...grove)
    for(const [x,y,z,scale] of garden)sites.push({x,y,z,scale})
  }
  // Beyond the two geometric LODs the projected canopy spans just a few
  // pixels. Use the orthographic Cycles render of TreeNear on a vertical
  // cutout, with the same pivot in metres and depth testing in the city.
  if(performance.now()>=deadline)await yieldToMap()
  const farPlane=keep(new T.PlaneGeometry(8,8)).translate(0,3.6,0)
  const cutout=keep(new T.MeshBasicMaterial({
    map:leaves,alphaTest:.24,side:T.DoubleSide,toneMapped:false
  }))
  const cards=keep(new T.InstancedMesh(farPlane,keep(season(cutout,true)),sites.length))
  cards.visible=cards.frustumCulled=false
  cards.instanceMatrix.setUsage(T.DynamicDrawUsage)
  if(performance.now()>=deadline)await yieldToMap()
  const near=instance('TreeNear',32),far=instance('TreeFar',320)
  if(performance.now()>=deadline)await yieldToMap()
  const update=treeInstances(sites,near,far,cards)
  const groups=[cards,near,far]
  let parent=null,disposed=false
  let enabled=false,prevX=Infinity,prevY=Infinity
  function attach(scene){
    if(disposed)throw Error('Street trees have been disposed')
    if(parent===scene&&parent)return api
    if(parent)throw Error('Street trees are already attached')
    try{
      for(const mesh of groups)scene.add(mesh)
    }catch(error){
      for(const mesh of groups)mesh.removeFromParent()
      throw error
    }
    parent=scene
    return api
  }
  function dispose(){
    if(disposed)return
    if(enabled)show(false)
    disposed=true
    parent=null
    for(const mesh of groups)mesh.removeFromParent()
    release()
  }
  function show(on){
    if(!parent)return
    enabled=on
    for(const mesh of originalTrees)mesh.visible=!on
    near.visible=far.visible=cards.visible=on
    prevX=Infinity
  }
  function position(x,y){
    if(!enabled||Math.hypot(x-prevX,y-prevY)<14)return false
    const fresh=prevX===Infinity
    prevX=x;prevY=y
    return update(x,y)||fresh
  }
  // Return the retained indices for shrub geometry in the master batch.
  function copy(obj,key,src,dest,write,start,count){
    if(!enabled||!planters.has(key)||obj.userData.layer!=='Planting'||
       !obj.material.name.startsWith('Leaf')&&obj.material.name!=='Bark'){
      dest.set(src.subarray(start,start+count),write)
      return write+count
    }
    if(obj.material.name==='Bark')return write
    const limit=planters.get(key)+1.9,pos=obj.geometry.attributes.position
    for(let i=start;i<start+count;i+=3){
      if(pos.getY(src[i])>limit)continue
      dest[write++]=src[i];dest[write++]=src[i+1];dest[write++]=src[i+2]
    }
    return write
  }
  function animate(dt){
    if(enabled&&wind.value>=0&&Number.isFinite(dt))wind.value+=T.MathUtils.clamp(dt,0,.1)
  }
  function warm(renderer,camera,target){
    if(parent||disposed)return
    renderer.initTexture?.(leaves)
    // Compile detached models against the city's light setup. The compiler
    // collects meshes synchronously, so attachment need not await the GPU.
    const batch=new T.Group()
    try{
      batch.add(...groups)
      return renderer.compileAsync(batch,camera,target)
    }finally{batch.clear()}
  }
  const api={attach,dispose,show,position,copy,animate,warm}
  return api
}
