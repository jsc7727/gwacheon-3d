// node apps/web/citizens/return-paths-check.mjs [--write]
// Only two named crossing links are permitted. No global navigation edits.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {avoidPoles} from '../walk/pole-avoidance.js'
import {createRouter} from '../walk/route.js'
import {smoothRoute,visibleSegment} from '../walk/sightline.js'
import {roadSpans} from '../walk/road-spans.js'
import {columns,columnRadius} from '../walk/bridge-columns.js'
import {returnService} from '../transit/return-service.js'
import {footfall} from '../walk/surface.js'
import {furniturePoles} from '../street-furniture.js'

const output=new URL('../../../packages/gis/return-walk.json',import.meta.url)
const hashes={}
function read(file){
  const bytes=readFileSync(new URL('../../../packages/assets/'+file,import.meta.url))
  hashes[file]=createHash('sha256').update(bytes).digest('hex')
  return file.endsWith('.json')?JSON.parse(bytes):bytes
}
const {bounds,poles,walls,channels}=read('walk.json'),stops=read('stops.json')
const raw=avoidPoles(read('walk-grid.bin'),bounds,furniturePoles)
const grid=raw.map(c=>c<48?c:0)
const route=createRouter(grid,bounds)
const obstacles=[...poles,...furniturePoles,...columns.map(([x,y])=>[x,y,columnRadius])]
const edges=[]
for(const ring of [...walls.slice(0,-1),...channels]){
  for(let i=2;i<ring.length;i+=2)edges.push([ring[i-2],ring[i-1],ring[i],ring[i+1]])
}
function clearance(x,y,u,v,a,b){
  const dx=u-x,dy=v-y, t=Math.min(1,Math.max(0,((a-x)*dx+(b-y)*dy)/(dx*dx+dy*dy||1)))
  return Math.hypot(x+t*dx-a,y+t*dy-b)
}
let minPole=Infinity,minWall=Infinity
function checkSegment([x,y],[u,v]){
  const l=Math.min(x,u)-1,r=Math.max(x,u)+1,s=Math.min(y,v)-1,n=Math.max(y,v)+1
  for(const [a,b,radius] of obstacles)minPole=Math.min(minPole,clearance(x,y,u,v,a,b)-radius-.08)
  for(const [a,b,c,d] of edges){
    if(Math.max(a,c)<l||Math.min(a,c)>r||Math.max(b,d)<s||Math.min(b,d)>n)continue
    const det=(u-x)*(d-b)-(v-y)*(c-a)
    if(det){
      const m=((a-x)*(d-b)-(b-y)*(c-a))/det,t=((a-x)*(v-y)-(b-y)*(u-x))/det
      assert(!(m>=0&&m<=1&&t>=0&&t<=1),'wall intersection')
    }
    minWall=Math.min(minWall,clearance(x,y,u,v,a,b),clearance(x,y,u,v,c,d),
      clearance(a,b,c,d,x,y),clearance(a,b,c,d,u,v))
  }
}
const bytes=read('dist/city.glb')
const {scene}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  .parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const objects=new Map()
scene.traverse(o=>{if(o.isMesh)objects.set(o.name,o)})
const ground=footfall(objects,()=>NaN)
const places={},paths={}
function place(id,name,xy){
  const [e,n]=xy
  places[id]={id,name,x:e,y:+ground(e,n).toFixed(4),z:-n}
  assert(Number.isFinite(places[id].y))
}

place('J07E','벌말로 교차로 동측',[-152.5,-93.5])
place('J07W','벌말로 교차로 서측',[-194.5,-78.5])
place('J09W','린파밀리에 교차로 서측',[-298.5,-498.5])
place('J09E','린파밀리에 교차로 동측',[-252.5,-507.5])
assert.deepEqual(returnService.stops.map(s=>s.id),['220000029','220000082'])
for(const {id,name,wait} of returnService.stops){
  place(id,name,wait)
  assert(Math.abs(places[id].y-wait[2])<.001)
}
const point=id=>stops[id]??[places[id].x,-places[id].z]
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
const checks={}
function footpath(start,finish){
  return smoothRoute(route(start,finish,{allCells:true}),grid,bounds)
}
function track(a,b){
  const key=a+'-'+b
  const crossing=key==='J07E-J07W'||key==='J09W-J09E'
  // At the seam by J07 use the interior of the modelled Garden_Walk.
  // The unconstrained A* shortcut clips the road edge by 1.32 m.
  const path=key==='B_14091-J07E'?
    [...footpath(point(a),[-125.5,-34.5]),[-127.5,-37.5],[-128.5,-46.5],[-132.5,-53.5],[-149.5,-90.5],point(b)]:
    crossing?[point(a),point(b)]:footpath(point(a),point(b))
  assert.deepEqual(path[0],point(a))
  assert.deepEqual(path.at(-1),point(b))
  const spans=roadSpans(path,raw,bounds)
  const j09=key==='J09W-J09E'
  if(j09){
    assert.equal(spans.length,1)
    const [[start,end]]=spans
    assert(start>1&&end-start>=41&&end-start<=43&&end<distance(...path)-1)
  }else assert.deepEqual(spans,[])
  // Retain every horizontal turn. Subdivide the height profile at curbs
  // and grade changes without rounding EN coordinates off the approved line.
  const points=[[...point(a),+ground(...point(a)).toFixed(4)]]
  let length=0,step=0
  for(let i=1;i<path.length;i++){
    const p=path[i-1],q=path[i]
    checkSegment(p,q)
    assert(visibleSegment(p,q,j09?raw:grid,bounds))
    const len=distance(p,q),steps=Math.ceil(len/.05),profile=[points.at(-1)]
    length+=len
    for(let j=1;j<=steps;j++){
      const x=p[0]+(q[0]-p[0])*j/steps,n=p[1]+(q[1]-p[1])*j/steps
      const z=+ground(x,n).toFixed(4)
      assert(Number.isFinite(z))
      step=Math.max(step,Math.abs(z-profile.at(-1)[2]))
      profile.push([x,n,z])
    }
    function compress(start,end){
      let peak=.006,split
      for(let j=start+1;j<end;j++){
        const z=profile[start][2]+(profile[end][2]-profile[start][2])*(j-start)/(end-start)
        const error=Math.abs(z-profile[j][2])
        if(error>peak){peak=error;split=j}
      }
      if(split){compress(start,split);compress(split,end)}
      else points.push(profile[end])
    }
    compress(0,steps)
  }
  console.log(a,b,Math.round(length)+'m',points.length,'nodes',step.toFixed(3)+'m max step')
  assert(step<.16)
  paths[key]=points
  checks[key]={anchors:path,metres:+length.toFixed(4),maxStepM:+step.toFixed(4),cost48:spans}
}

track('B_14091','J07E')
track('J07E','J07W')
track('J07W','220000029')
track('220000082','J09W')
track('J09W','J09E')
track('J09E','B_12676')
console.log({minPole,minWall})
assert(minPole>=.355&&minWall>=.355)
const data={hashes,checks,places,paths}
if(process.argv.includes('--write'))writeFileSync(output,JSON.stringify(data)+'\n')
else assert.deepEqual(JSON.parse(readFileSync(output)),data)

if(!process.argv.includes('--write')){
  const {returnPlaces,returnPaths}=await import('./return-paths.js')
  assert.deepEqual(returnPlaces,places)
  assert.deepEqual(returnPaths,paths)
  const audit=JSON.parse(readFileSync(new URL('return-walk-review.json',output)))
  // The municipal intersection audit is tied to the exact survey and
  // alignment. Regenerating an EN profile cannot silently approve it.
  for(const [file,digest] of Object.entries(audit.inputs)){
    const source=readFileSync(new URL(file,output))
    assert.equal(createHash('sha256').update(source).digest('hex'),digest,file)
  }
  const stopsAt=read('stops.json')
  let samples=0,maxError=0,crossings=0
  for(const [key,points] of Object.entries(returnPaths)){
    const metrics=audit.measurements[key],cross=key==='J07E-J07W'||key==='J09W-J09E'
    if(cross){
      crossings++
      assert(metrics.streetAfterSubtractingPavingM>38)
      assert.equal(Object.keys(metrics.municipalPavingM).length,2)
    }else assert.equal(metrics.streetAfterSubtractingPavingM,0)
    assert.deepEqual(metrics.barrierIntersections,[])
    for(const [index,id] of key.split('-').entries()){
      const endpoint=index?points.at(-1):points[0]
      const stop=returnPlaces[id]
      if(stop)assert.deepEqual(endpoint,[stop.x,-stop.z,stop.y])
      else assert.deepEqual(endpoint.slice(0,2),stopsAt[id])
    }
    let metres=0
    for(let i=1;i<points.length;i++){
      const p=points[i-1],q=points[i],d=distance(p,q)
      assert(d>0)
      metres+=d
      // Probe inside compressed intervals, independently of the 5 cm
      // generator samples. A kerb can contain a 14.7 cm discontinuity.
      for(let j=0,n=Math.ceil(d/.01);j<n;j++){
        const t=(j+.5)/n
        const e=p[0]+t*(q[0]-p[0]),north=p[1]+t*(q[1]-p[1]),z=p[2]+t*(q[2]-p[2])
        const cost=raw[(Math.floor(north)-bounds[1])*(bounds[2]-bounds[0])+Math.floor(e)-bounds[0]]
        assert(cost>0&&(cost<48||key==='J09W-J09E'))
        const error=Math.abs(z-ground(e,north))
        assert(error<(cross?.06:.15),key+' '+error)
        maxError=Math.max(maxError,error)
        samples++
      }
    }
    assert(Math.abs(metres-checks[key].metres)<.0001)
  }
  assert.equal(crossings,2)
  console.log({samples,maxError,crossings})
}
