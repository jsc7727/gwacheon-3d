// Run with node apps/web/walk/outfits/physics/solver-check.mjs.
// Metre-scale cloth fixtures. No renderer, asset loader or frame clock.
import assert from 'node:assert/strict'
import {clothSolver} from './solver.js'

const dt=1/60,still={x:0,y:0,z:0}
const fabric={density:.30,friction:.52,bend:.014,stretch:.00016,damping:5,thickness:.0025,tether:.03}
const close=(a,b,tolerance=1e-6)=>assert(Math.abs(a-b)<tolerance,a+' vs '+b)
function make(xyz,faces,pins,options={}){
  const positions=Float32Array.from(xyz),index=Uint16Array.from(faces)
  const mesh=clothSolver({positions,triangles:index,pins:Float32Array.from(pins),
    material:{...fabric,...options},spacing:.05})
  assert.notEqual(positions,mesh.positions)
  assert.equal(mesh.positions.length,positions.length)
  return {...mesh,rest:positions}
}
function sheet(w,h,horizontal=false,options){
  const xyz=[],faces=[],pins=[]
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const n=j*w+i
    xyz.push(.05*i,horizontal?1:1-.05*j,horizontal?.05*j:0)
    pins.push(j===0?1:0)
    if(i&&j)faces.push(n-w-1,n-1,n,n,n-w,n-w-1)
  }
  return make(xyz,faces,pins,options)
}

for(const horizontal of [false,true]){
  const cloth=sheet(8,8,horizontal)
  const {rest,positions,stats}=cloth
  const saved=rest.slice()
  assert.equal(stats.edges,161)
  assert.equal(stats.shears,98)
  assert.equal(stats.bends,133)
  for(let i=0;i<180;i++){
    cloth.step(dt,rest)
    assert.equal(stats.maxPinError,0)
    assert(stats.maxOffset<=fabric.tether+1e-7)
    assert.equal(stats.selfContacts,0)
    assert.deepEqual(positions.slice(0,8*3),rest.slice(0,8*3))
  }
  const drop=rest.at(-2)-positions.at(-2)
  assert(drop>.01&&drop<=.03001)
  assert(stats.maxStrain<.075)
  assert(stats.maxSpeed<.001)
  assert.deepEqual(rest,saved)
  console.log(horizontal?'Drape':'Hanging hem',{drop,maxStrain:stats.maxStrain})
  // Acceleration includes gravity exactly once. A rigidly translated pose
  // does not introduce an artificial velocity spike.
  cloth.reset(rest)
  const shifted=rest.map((v,i)=>v+[.4,.8,-.2][i%3])
  cloth.step(dt,shifted,[],still)
  close(stats.maxSpeed,0,.0001)
  const strained=rest.slice()
  strained[strained.length-3]+=.018
  cloth.reset(strained)
  cloth.step(dt,strained,[],still)
  assert(stats.maxOffset>.003,'Reset must not re-cut the rest pattern')
  assert.deepEqual(cloth.reset(),rest)
  assert.equal(stats.steps,0)
}

// Vary compliance with identical fixed edge and reference normals. Reversing
// both faces must preserve the physical restoring torque of the hinge.
function fold(bend,reverse=false){
  const strip=make([0,0,0,.1,0,0,0,.1,0,0,-.1,0],reverse?[2,1,0,3,0,1]:[0,1,2,1,0,3],[1,1,1,0],{bend,tether:.1})
  strip.positions[11]=.04
  strip.step(dt,strip.rest,[],still)
  return strip.positions[11]
}
assert(Math.abs(fold(0))<.0001)
assert(fold(.001)<fold(.01)&&fold(.01)<fold(1))
close(fold(.01),fold(.01,true))
const pins=make([0,0,0, .1,0,0, .2,0,0],[],[0,.5,1])
pins.step(dt,pins.rest)
close(pins.positions[1],-9.81*dt*dt)
close(pins.positions[4],pins.positions[1]*.5)
assert.equal(pins.positions[7],0)

// The free vertex crosses a triangle between time samples. A point-point
// solver would miss this contact in the middle of the large face.
for(const side of [-1,1]){
  const cloth=make([-.09,0,-.09,.09,0,-.09,0,0,.09,0,.002*side,0],[0,1,2],[1,1,1,0])
  cloth.step(dt,cloth.rest,[],{x:0,y:-side*9.81,z:0})
  assert.equal(cloth.stats.selfContacts,1)
  close(cloth.positions[10],side*2*fabric.thickness)
}
const adjacent=make([0,0,0,.1,0,0,0,.1,0,.04,.04,.0002],[0,1,2,1,0,3],[1,1,1,0])
adjacent.step(dt,adjacent.rest,[],still)
assert.equal(adjacent.stats.selfContacts,0)
function contact(friction,ball=false){
  const o=make([.095,0,0],[],[0],{friction})
  const capsule={a:{x:0,y:ball?0:-1,z:0},b:{x:0,y:ball?0:1,z:0},radius:.1,part:'arm'}
  o.step(dt,o.rest,[capsule],{x:-8,y:9,z:0})
  assert(o.stats.bodyContacts>0)
  close(o.stats.maxPenetration,0)
  assert(o.positions[0]>=.102)
  return o.positions[1]
}
assert(contact(0)>contact(.65))
contact(.4,true)
// Contact wins over the tether even at the exact centre of a sphere.
// A pinned seam inside the same collision object remains fully fixed.
const trapped=make([0,0,0,0,0,0],[],[0,1])
trapped.step(dt,trapped.rest,[{a:still,b:still,radius:.12,part:'bag'}],still)
assert.equal(trapped.stats.contactPart,'bag')
close(trapped.stats.maxPenetration,0)
close(trapped.stats.maxOffset,.1225)
close(trapped.stats.maxTetherExcess,.0925)
assert.equal(trapped.stats.maxPinError,0)
assert(trapped.stats.maxSpeed<.1,'Large contact correction fed back as a velocity spike')
// Simple alternating projection oscillates between these two opposed
// surfaces. The point must escape sideways and settle without jitter.
const limbs=[-.04,.04].map(x=>({a:{x,y:-.15,z:0},b:{x,y:.15,z:0},radius:.055,part:'leg'}))
const between=make([0,0,0],[],[0])
for(let frame=0;frame<30;frame++){
  between.step(dt,between.rest,limbs,still)
  close(between.stats.maxPenetration,0)
  const [x,y,z]=between.positions
  for(const limb of limbs)assert(Math.hypot(x-limb.a.x,z)>=limb.radius+fabric.thickness)
  assert(Math.hypot(x,y,z)<.047)
}
assert(between.stats.maxSpeed<.001)
assert.throws(()=>between.step(dt,between.rest,[{...limbs[0],radius:NaN}],still),RangeError)
// A bag reaches 42.5 mm beyond this pattern's ordinary tether. Contact is
// shared with neighbouring triangles rather than stretching one edge.
const panel=sheet(8,8),centre={x:.15,y:.75,z:-.02}
const bag={a:centre,b:centre,radius:.09,part:'bag'}
for(let j=0;j<60;j++){
  panel.step(dt,panel.rest,[bag],still)
  const {stats,positions}=panel
  assert(stats.maxTetherExcess>.042&&stats.maxTetherExcess<.045)
  assert(stats.maxElongation<.24&&stats.maxCompression<.15)
  assert(stats.maxPinError===0&&stats.maxPenetration===0)
  for(let i=0;i<positions.length;i+=3){
    const d=Math.hypot(positions[i]-centre.x,positions[i+1]-centre.y,positions[i+2]-centre.z)
    assert(d>=bag.radius+fabric.thickness)
  }
}

// A population of small patches, moving targets, wind, close-fitting
// capsules and a violent impulse. Report timing without a hardware cutoff.
const patches=Array.from({length:10},()=>sheet(8,8))
const capsule={a:{x:.17,y:.68,z:-.047},b:{x:.17,y:.91,z:-.047},radius:.053,part:'leg'}
const targets=patches[0].rest.slice(),saved=targets.slice()
const steps=240
let start,contacts=0
for(let j=0;j<steps;j++){
  if(j===40)start=performance.now()
  for(let i=0;i<targets.length;i+=3)targets[i+2]=.006*Math.cos(.08*j+.013*i)
  const a={x:9*Math.sin(.04*j),y:-9.81,z:j===151?1e5:8*Math.cos(.1*j)}
  for(const mesh of patches){
    mesh.step(dt,targets,[capsule],a)
    const {stats}=mesh
    assert(stats.maxPinError===0&&stats.maxOffset<=.030001&&stats.maxSpeed<=3.00001)
    contacts+=stats.bodyContacts
  }
}
const ms=(performance.now()-start)/(steps-40)
assert(contacts>0)
for(const m of patches){
  assert(m.positions.every(Number.isFinite))
  assert.deepEqual(m.positions,patches[0].positions)
  assert.deepEqual(m.rest,saved)
}
assert.throws(()=>patches[0].step(-dt,targets),RangeError)
assert.throws(()=>make([0,0,0],[0,1,2],[0]),RangeError)
console.log('XPBD: 640 particles in ten patches, ms/step',ms.toFixed(3),'capsule corrections',contacts)
