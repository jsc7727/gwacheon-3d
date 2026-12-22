import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
import data from './overview-buses.json' with {type:'json'}
import {footfall} from './walk/surface.js'

// Display study in local ENU metres. The GBIS positions, ARS codes and route
// lists come from packages/gis/overview-buses.json (2026-12-21). The pole,
// enamel, dimensions and facing are illustrative, not a shelter inventory.
// Only 3 of 32 points are both inside the exported Road_Paving and municipal
// RDL_SWAR_AS and outside RDL_RDAR_AS (15129912, 2026-01-14). Normals point
// towards the nearest carriageway. No snap to a road or to a former stop.
const directions={
  '220000028':[-.88233255,.47062646],
  '220000029':[-.92240187,.38623153],
  '220000092':[-.97878661,.20488233]
}
const stops=data.stops.filter(s=>directions[s.id])
export const furniturePoles=stops.map(s=>[s.x,s.y,.085])

// Subset of retained RDL_STLT_PS centres with a full 17 cm disk inside the
// same sidewalk mask. Use the GLB height. Never create a missing lamp.
const eligible=new Set([
  [-260.91,-326.98],[-208.56,-286.87],[-253.19,-275.73],[-198.67,-238.46],[-240.58,-228.8],
  [-187.02,-191.59],[-232.04,-179.97],[-173.41,-146.48],[-314.6,-781.34],[-305.34,-740.66],
  [-343.55,-717.22],[-288.79,-677.52],[-331.15,-669.04],[-279.01,-628.65],[-321,-619.29],
  [-268.79,-579.07],[-310.96,-571.17],[-258.86,-530.15],[-134.61,-47.01],[-174.49,-25.66],
  [-119.82,-16.34],[-156.81,5.92],[-96.02,27.85],[-132.92,49.79],[-72.03,67.78],[-107.26,92.65],
  [-45.04,107.88],[-16.17,147.44],[-49.91,174.16],[14.28,184.66],[47.33,220.66],[13.75,247.81],
  [82.05,256.99],[49.54,286.15],[114.73,289.79],[-300.81,-520.66],[-248.64,-480.91],
  [-290.82,-471.61],[-238.46,-431.91],[-281.48,-425.57],[-228.59,-382.92],[-218.34,-332.91],
  [-213.97,-132.12],[-157.91,-102.1],[-198.05,-84.34],[-359.06,-765.45]
].map(([x,y])=>x.toFixed(2)+','+y.toFixed(2)))

function lamps(mesh){
  const found=[]
  if(!mesh?.geometry?.index||mesh.userData.layer!=='Lamps')return found
  const {index,attributes:{position:p}}=mesh.geometry
  for(let i=0;i<index.count;i+=30){
    let y=Infinity,x=0,z=0,count=0
    for(let j=i;j<i+30;j++)y=Math.min(y,p.getY(index.getX(j)))
    for(let j=i;j<i+30;j++){
      const k=index.getX(j)
      if(p.getY(k)>y+.005)continue
      x+=p.getX(k);z+=p.getZ(k);count++
    }
    if(count!==15)continue
    x/=count;z/=count
    if(eligible.has(x.toFixed(2)+','+(-z).toFixed(2)))found.push([x,y+.1,z])
  }
  return found
}

function fitting(stop){
  const parts=[]
  function part(g,hex,y){
    const c=new T.Color(hex),attr=new T.BufferAttribute(new Float32Array(g.attributes.position.count*3),3)
    for(let i=0;i<attr.count;i++)attr.setXYZ(i,c.r,c.g,c.b)
    parts.push(g.translate(0,y,0).setAttribute('color',attr))
  }
  const tube=(c,r,top,y,h)=>part(new T.CylinderGeometry(top,r,h,16),c,y)
  if(stop){
    tube(0x414d56,.08,.075,.052,.138)
    tube(0x9ca9ad,.056,.049,1.177,2.24)
    tube(0x1c5a64,.059,.058,.395,.66)
    for(const h of [.12,.70,1.98,2.147])tube(0xd4dee0,.064,.064,h,.032)
    part(new T.BoxGeometry(1.36,.9,.12),0x1b3541,2.63)
    part(new T.BoxGeometry(1.377,.043,.137),0x237d77,3.078)
  }else{
    // Collars on existing five-sided shafts. All radii fit within the
    // original .15 m lamp exclusion, even at the flared foot.
    tube(0x363d42,.149,.148,.04,.105)
    tube(0x747b7a,.144,.131,.39,.613)
    tube(0x464e52,.132,.114,.756,.132)
    for(const y of [.131,.657,.705,1.072,2.025,7.82])tube(0xadb2ae,y<.72?.149:.118,y<.72?.149:.118,y,.032)
    tube(0xecd596,.12,.12,1.145,.082)
    tube(0x363e42,.114,.149,7.953,.186)
  }
  return mergeGeometries(parts)
}

function boardMaterial(){
  const routes=new Map(data.routes.map(r=>[r.id,r.no]))
  const c=document.createElement('canvas')
  c.width=768;c.height=480*stops.length
  const ctx=c.getContext('2d')
  for(const stop of stops){
    ctx.fillStyle='#f5f7f4';ctx.fillRect(0,0,768,480)
    ctx.fillStyle='#14524f';ctx.fillRect(0,0,768,141)
    ctx.fillStyle='#fbfffe'
    ctx.font='bold 55px sans-serif'
    ctx.fillText(stop.name,29,93,480)
    ctx.font='bold 39px sans-serif';ctx.fillText(stop.ars,595,87)
    ctx.textAlign='center';ctx.font='bold 41px sans-serif'
    stop.routes.forEach((id,i)=>{
      const x=29+i%4*183,y=161+Math.floor(i/4)*88
      ctx.fillStyle='#e0e8e9';ctx.fillRect(x,y,163,73)
      ctx.fillStyle='#173653';ctx.fillText(routes.get(id),x+81,y+51,149)
    })
    ctx.textAlign='left';ctx.fillStyle='#465d64';ctx.font='26px sans-serif'
    ctx.fillText('경기버스  ·  경유 노선 안내     '+data.asOf,29,456)
    ctx.translate(0,480)
  }
  const texture=new T.CanvasTexture(c)
  texture.colorSpace=T.SRGBColorSpace
  const material=new T.MeshBasicMaterial({map:texture,toneMapped:false})
  material.customProgramCacheKey=()=> 'gbis-stop-atlas'
  material.onBeforeCompile=shader=>{
    shader.vertexShader='attribute float boardIndex;\n'+shader.vertexShader.replace('#include <uv_vertex>',`
      #include <uv_vertex>
      vMapUv.y=1.-(boardIndex+.004+.992*(1.-vMapUv.y))/${stops.length}.;
    `)
  }
  return material
}

export function streetFurniture(objects,buildings){
  const group=new T.Group()
  group.name='StreetFurniture'
  const pavement=objects.get('Road_Paving')
  if(!pavement)return {group,update(){},poles:[]}
  const grade=footfall(new Map([['Road_Paving',pavement]]),()=>NaN)
  const matrix=new T.Matrix4()
  const metal=new T.MeshStandardMaterial({vertexColors:true,metalness:.29,roughness:.49})
  function batch(name,g,m,n){
    const obj=new T.InstancedMesh(g,m,n)
    obj.name=name
    obj.raycast=()=>{}
    obj.frustumCulled=false
    obj.count=0
    group.add(obj)
    return obj
  }
  const sites=[]
  for(const [i,s] of stops.entries()){
    const y=grade(s.x,s.y)
    if(!(Math.abs(y-s.z)<.03))continue
    const [east,north]=directions[s.id]
    sites.push({x:s.x,y,z:-s.y,angle:Math.atan2(east,-north),i})
  }
  const shafts=lamps(objects.get('Lamps_Lamp'))
  const lamp=batch('ExistingLampCollars',fitting(false),metal,shafts.length)
  const post=batch('GBISPoles',fitting(true),metal,sites.length)
  const plane=new T.PlaneGeometry(1.298,.844)
  const atlas=new T.InstancedBufferAttribute(new Float32Array(sites.length*2),1)
  plane.setAttribute('boardIndex',atlas)
  const labels=batch('GBISBoards',plane,boardMaterial(),sites.length*2)
  function update(camera,layers,night){
    const close=camera.isPerspectiveCamera||(camera.right-camera.left)/camera.zoom<550
    group.visible=!!(close&&layers.has('Detail'))
    if(!group.visible)return
    const {x,z}=camera.isPerspectiveCamera?camera.position:{x:0,z:0}
    const near=(a,b)=>!camera.isPerspectiveCamera||(a-x)**2+(b-z)**2<116**2
    lamp.count=post.count=labels.count=0
    if(layers.has('Lamps'))for(const p of shafts)if(near(p[0],p[2])){
      lamp.setMatrixAt(lamp.count++,matrix.makeTranslation(...p))
    }
    if(layers.has('Road'))for(const s of sites)if(near(s.x,s.z)){
      post.setMatrixAt(post.count++,matrix.makeRotationY(s.angle).setPosition(s.x,s.y,s.z))
      for(const angle of [s.angle,s.angle+Math.PI]){
        matrix.makeRotationY(angle).setPosition(s.x+.064*Math.sin(angle),s.y+2.63,s.z+.064*Math.cos(angle))
        atlas.setX(labels.count,s.i)
        labels.setMatrixAt(labels.count++,matrix)
      }
    }
    labels.material.color.setScalar(.94-.42*(night?.value??night??0))
    for(const o of [lamp,post,labels]){
      o.visible=o.count>0
      if(o.visible)o.instanceMatrix.needsUpdate=true
    }
    if(labels.visible)atlas.needsUpdate=true
  }
  return {group,update,poles:sites.map(s=>[s.x,-s.z,.085]),sites,shafts}
}
