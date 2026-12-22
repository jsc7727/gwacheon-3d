import assert from 'node:assert/strict'
import { readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { NodeIO } from '@gltf-transform/core'

/**
 * dist/zelkova-ue.json v1
 *
 * Three local-space static meshes, detailed to distant. positions and
 * normals are flat XYZ triples, colors are sRGB triples in [0,1], indices
 * are zero-based triangles. All LODs share the same ground pivot. The
 * Blender source for Zelkova.glb uses a two-sided vertex-color material.
 *
 * instances[i] = [eastCm, southCm, upCm, yawDegrees, uniformScale].
 * Coordinates are relative to the city origin and 55 m elevation datum.
 * Roots already include ground offsets. The first streetCount instances
 * match the 0.19 m walk poles, then forestCount illustrative woodland
 * crowns follow the city GLB order. Optional gardenCount instances are
 * last, in walk.gardenTrees order. Planter trees remain in the city FBX.
 */
const q = n => Math.round(n * 1e6) / 1e6
const srgb = c => q(c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055)

// Blender exports glTF (east, up, south) in metres. Keep triangle order:
// swapping Y/Z already changes handedness for Unreal's front face.
function treeMesh(node) {
  const name = node.getName()
  assert.deepEqual(node.getTranslation(), [0, 0, 0], name)
  assert.deepEqual(node.getScale(), [1, 1, 1], name)
  assert.deepEqual(node.getRotation(), [0, 0, 0, 1], name)
  const primitives = node.getMesh().listPrimitives()
  assert.equal(primitives.length,1,name)
  const [mesh] = primitives
  const pos = mesh.getAttribute('POSITION'), normal = mesh.getAttribute('NORMAL')
  const color = mesh.getAttribute('COLOR_0')
  const out = { name, positions: [], normals: [], colors: [], indices: Array.from(mesh.getIndices().getArray()) }
  for (let i = 0; i < pos.getCount(); i++) {
    const [x,y,z] = pos.getElement(i, [])
    const [nx,ny,nz] = normal.getElement(i, [])
    const [r,g,b] = color.getElement(i, [])
    out.positions.push(q(x*100),q(z*100),q(y*100))
    out.normals.push(q(nx),q(nz),q(ny))
    out.colors.push(srgb(r),srgb(g),srgb(b))
  }
  return out
}

// TreeFar in apps/blender/tree_asset.py has ten limbs. Keep trunk rings
// and limb tips, fitting a small hull around each fork's leaf clusters.
// Unlike decimating loose leaves this keeps the silhouette at distance.
function distantTree(src) {
  assert.equal(src.positions.length, 1036*3, 'Recheck TreeFar fork layout')
  assert.equal(src.indices.length, 1420*3, 'Recheck TreeFar triangles')
  const positions=[], normals=[], colors=[], indices=[]
  function branch(start, sides, rings) {
    const base = positions.length/3
    for (const ring of rings) {
      const offset = 3*(start + ring*sides)
      for (const [target, source] of [[positions,src.positions],[normals,src.normals],[colors,src.colors]]) {
        target.push(...source.slice(offset, offset+3*sides))
      }
    }
    for (let r=1; r<rings.length; r++) {
      const lo = base+(r-1)*sides
      for (let i=0; i<sides; i++) {
        const a=lo+i, b=lo+(i+1)%sides
        indices.push(a,b,b+sides,a,b+sides,a+sides)
      }
    }
  }
  branch(0,6,[0,3,5])
  for (let limb=0; limb<10; limb++) {
    const start=36+limb*100
    branch(start,3,[0,3])
    for (let fork=0; fork<3; fork++) {
      // Each fork contributes six wood vertices and 3 x 7 foliage
      // vertices. The last fork also contains the terminal leaf cluster.
      const first=start+12+fork*27+6, count=fork===2 ? 28 : 21
      const xyz=[0,1,2].map(c=>Array.from({length:count},(_,i)=>src.positions[(first+i)*3+c]))
      const lo=xyz.map(a=>Math.min(...a)), hi=xyz.map(a=>Math.max(...a))
      const base=positions.length/3
      for (const dir of [[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1]]) {
        const c=dir.findIndex(v=>v!==0)
        const tip=dir[c]>0 ? hi[c] : lo[c]
        const hit=3*(first+xyz[c].indexOf(tip))
        for (let d=0; d<3; d++) {
          positions.push(d===c ? tip : q((lo[d]+hi[d])*.5))
          normals.push(dir[d])
          colors.push(src.colors[hit+d])
        }
      }
      for (let i=0; i<4; i++) {
        const a=base+i, b=base+(i+1)%4
        indices.push(base+4,b,a,base+5,a,b)
      }
    }
  }
  return {name:'TreeDistant',positions,normals,colors,indices}
}

function geometry(node) {
  const name=node.getName()
  const primitives=node.getMesh().listPrimitives()
  assert.equal(primitives.length,1,name)
  const [prim]=primitives
  assert.deepEqual(node.getScale(),[1,1,1],name)
  assert.deepEqual(node.getRotation(),[0,0,0,1],name)
  const pos=prim.getAttribute('POSITION'), ix=prim.getIndices().getArray()
  assert.equal(pos.getType(),'VEC3',name)
  return [pos.getArray(),ix]
}

function checkStems(nodes,layer,anchors) {
  const bark=nodes.find(n=>n.getName()===layer+'_Bark')
  if(!anchors.length && !bark)return
  assert.equal(bark?.getExtras().layer,layer,'Missing '+layer+' stems')
  assert.deepEqual(bark.getTranslation(),[0,0,0])
  const [pos,ix]=geometry(bark)
  // Each exported stem has five quads. Verify its bottom-ring centre
  // against the exact collision point used by apps/web/walk/trees.js.
  assert.equal(ix.length,anchors.length*30,layer+' count differs from walk.json')
  for (let i=0; i<anchors.length; i++) {
    let bottom=Infinity,top=-Infinity,east=0,north=0,count=0
    for(let k=i*30;k<i*30+30;k++){
      const z=pos[3*ix[k]+1]
      bottom=Math.min(bottom,z)
      top=Math.max(top,z)
    }
    for(let k=i*30;k<i*30+30;k++){
      const j=3*ix[k]
      if(pos[j+1]===bottom){east+=pos[j];north-=pos[j+2];count++}
    }
    assert.equal(count,15,'Unrecognized tree stem '+i)
    const [x,y,z,scale]=anchors[i]
    assert.ok(Math.hypot(east/count-x,north/count-y)<.002,'Misaligned '+layer+' tree '+i)
    if(layer==='Grove'){
      assert.ok(Math.abs(bottom-z)<.002 && scale>0 &&
        Math.abs(top-bottom-3.64*scale)<.002,'Garden Z/scale mismatch '+i)
    }
  }
}

function collectSites(nodes,walk) {
  const poles=walk.poles.filter(p=>p[2]===.19)
  checkStems(nodes,'Trees',poles)
  const sites=poles.map(([x,y])=>({x,y,scale:(6.33+.85*Math.sin(x*3.14+y*1.82))/7.169,sink:.08}))
  // Same 20-triangle crowns and lowest apices as web/walk/woodland.js.
  for(const node of nodes){
    if(node.getExtras().layer!=='Canopy')continue
    const [pos,ix]=geometry(node)
    const [tx,,tz]=node.getTranslation()
    assert.equal(ix.length%60,0,node.getName())
    for(let i=0; i<ix.length; i+=60){
      let root=ix[i]*3, top=-Infinity, r2=0
      for(let k=i;k<i+60;k++){
        const j=ix[k]*3
        if(pos[j+1]<pos[root+1])root=j
        top=Math.max(top,pos[j+1])
      }
      for(let k=i;k<i+60;k++){
        const j=ix[k]*3
        r2=Math.max(r2,(pos[j]-pos[root])**2+(pos[j+2]-pos[root+2])**2)
      }
      assert.ok(r2>=10 && r2<=85 && top-pos[root+1]<=21,'Unrecognized crown '+i)
      sites.push({x:pos[root]+tx,y:-pos[root+2]-tz,scale:Math.max(1.2,Math.min(1.92,Math.sqrt(r2)*.246)),sink:.09})
    }
  }
  return {sites,streetCount:poles.length}
}

// Intersect the same triangles as apps/web/walk/surface.js. Bin points
// instead of geometry to keep the packer's extra memory bounded.
function projectToGround(nodes,sites) {
  const bins=new Map(),cell=x=>Math.floor(x/12),key=(i,j)=>i*1024+j
  for(const site of sites){
    const k=key(cell(site.x),cell(site.y))
    if(!bins.has(k))bins.set(k,[])
    bins.get(k).push(site)
    site.z=-Infinity
  }
  const targets=new Set(['Ground','Roads','RoadWidths','Forest','Park','Water'])
  for(const node of nodes){
    if(!targets.has(node.getName())&&!['Road','Width','Highway','Garden','River','GardenGround'].includes(node.getExtras().layer))continue
    const [pos,ix]=geometry(node),[tx,ty,tz]=node.getTranslation()
    for(let k=0;k<ix.length;k+=3){
      const a=3*ix[k],b=3*ix[k+1],c=3*ix[k+2]
      const x=pos[a]+tx,y=-pos[a+2]-tz,z=pos[a+1]+ty
      const u=pos[b]+tx-x,v=-pos[b+2]-tz-y,r=pos[c]+tx-x,s=-pos[c+2]-tz-y
      const det=u*s-v*r
      if(Math.abs(det)<1e-10)continue
      const maxX=cell(x+Math.max(0,u,r)),maxY=cell(y+Math.max(0,v,s))
      for(let i=cell(x+Math.min(0,u,r));i<=maxX;i++){
        for(let j=cell(y+Math.min(0,v,s));j<=maxY;j++){
          const points=bins.get(key(i,j))
          if(!points)continue
          for(const p of points){
            const dx=p.x-x,dy=p.y-y
            const alpha=s/det*dx-r/det*dy,beta=u/det*dy-v/det*dx
            if(alpha>=-1e-5&&beta>=-1e-5&&alpha+beta<=1.00001){
              p.z=Math.max(p.z,z+alpha*(pos[b+1]+ty-z)+beta*(pos[c+1]+ty-z))
            }
          }
        }
      }
    }
  }
}

function fallbackHeight(walk,x,y){
  const {origin,step,zMM}=walk
  const u=Math.max(0,Math.min(zMM[0].length-1.000001,(x-origin[0])/step))
  const v=Math.max(0,Math.min(zMM.length-1.000001,(y-origin[1])/step))
  const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j
  return ((1-Math.max(a,b))*zMM[j][i]+Math.min(a,b)*zMM[j+1][i+1]+
    Math.max(a-b,0)*zMM[j][i+1]+Math.max(b-a,0)*zMM[j+1][i])*.001-.031
}

function verifyLod({name,positions,normals,colors,indices}){
  const size=positions.length
  assert.equal(size,normals.length,name)
  assert.equal(size,colors.length,name)
  assert.ok(positions.every(Number.isFinite) && colors.every(c=>c>=0 && c<=1),name)
  assert.ok(indices.length>0 && indices.length%3===0 &&
    indices.every(k=>Number.isInteger(k) && k>=0 && 3*k<size),name)
  let min=Infinity,max=-Infinity
  for(let i=0;i<size;i+=3){
    assert.ok(Math.abs(Math.hypot(normals[i],normals[i+1],normals[i+2])-1)<1e-5,name)
    min=Math.min(min,positions[i+2])
    max=Math.max(max,positions[i+2])
  }
  assert.ok(min===0 && Math.abs(max-716.9)<1,'Zelkova pivot or scale changed: '+name)
  // Clockwise in UE. Catch zero-area faces and back-facing clusters
  // before committing a new low-poly mesh to the shared build.
  for(let i=0;i<indices.length;i+=3){
    const a=3*indices[i],b=3*indices[i+1],c=3*indices[i+2]
    const u=positions[b]-positions[a],v=positions[b+1]-positions[a+1],w=positions[b+2]-positions[a+2]
    const x=positions[c]-positions[a],y=positions[c+1]-positions[a+1],z=positions[c+2]-positions[a+2]
    const n=k=>normals[a+k]+normals[b+k]+normals[c+k]
    assert.ok((v*z-w*y)*n(0)+(w*x-u*z)*n(1)+(u*y-v*x)*n(2)<0,name+' winding')
  }
}

export async function packZelkova(city,output='dist'){
  const lib=await new NodeIO().read('Zelkova.glb')
  const lods=['TreeNear','TreeFar'].map(name=>treeMesh(lib.getRoot().listNodes().find(n=>n.getName()===name)))
  lods.push(distantTree(lods[1]))
  lods.forEach(verifyLod)
  const nodes=city.getRoot().listNodes()
  const walk=JSON.parse(await readFile('walk.json','utf8'))
  const {sites,streetCount}=collectSites(nodes,walk)
  projectToGround(nodes,sites)
  const forestCount=sites.length-streetCount
  const garden=walk.gardenTrees??[]
  checkStems(nodes,'Grove',garden)
  assert.deepEqual(walk.poles.filter(p=>p[2]===.16),garden.map(([x,y])=>[x,y,.16]),
    'Garden tree collision anchors differ from walk.json')
  // Garden XYZ already includes planting depth. Re-projecting here would
  // lift roots onto nearby parapets or apply a second sink.
  for(const [x,y,z,scale] of garden)sites.push({x,y,z,scale,sink:0})
  const instances=sites.map(({x,y,z,scale,sink})=>{
    if(z===-Infinity)z=fallbackHeight(walk,x,y)
    const yaw=-(x+y)*180/Math.PI
    const transform=[q(100*x),q(-100*y),q(100*(z-sink)),q(yaw-360*Math.round(yaw/360)),q(scale)]
    assert.ok(transform.every(Number.isFinite),'Invalid Zelkova instance')
    return transform
  })
  const {counts}=JSON.parse(await readFile('daylight.json','utf8'))
  const {publicRealm}=JSON.parse(await readFile('map.json','utf8'))
  assert.equal(streetCount,counts.trees,'Missing street trees')
  // Match the original Blender planting audit and web/walk/trees-check.mjs.
  assert.equal(forestCount,5207-publicRealm.riverCrownExclusions,'Missing woodland crowns')
  const data={version:1,streetCount,forestCount,gardenCount:garden.length,lods,instances}
  await writeFile(join(output,'zelkova-ue.json'),JSON.stringify(data))
  console.log('Zelkova:',streetCount,'mapped trees,',forestCount,'forest crowns,',
    garden.length,'garden trees, triangles',lods.map(l=>l.indices.length/3))
}
