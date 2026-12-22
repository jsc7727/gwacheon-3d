import assert from 'node:assert/strict'
import {OrthographicCamera,PerspectiveCamera,Vector3} from 'three'
import {lighting,weights} from './climate.js'
import {overviewSky,skyFragment} from './overview-sky.js'

const env={hour:{value:13},weather:{value:new Vector3()},seasons:{value:weights(1)}}
const test=overviewSky(env)
const {gcVapour,gcSkyPlane,gcSkyPhase,gcSkyLight}=test.uniforms
const plane=gcSkyPlane.value,p=gcSkyPhase.value,sun=gcSkyLight.value
assert.equal(gcVapour.value,null)
assert.equal(test.uniforms.gcSkyWeather,env.weather)
assert.equal(test.uniforms.gcSkySeasons,env.seasons)
let texture,poses=0,minGap=Infinity
// Verify the home composition against the whole projected survey rectangle
// at a conservative 25 m above the model origin. Camera motion and actual
// roof silhouettes are intentionally handled by the composited depth test.
function checkScreen(w,h){
  const width=Math.max(2010,1380*w/h),height=width*h/w
  const c=new OrthographicCamera(-width/2,width/2,height/2,-height/2,1,9000)
  const target=new Vector3(0,0,25)
  c.position.copy(w<h?new Vector3(-195,2180,1120):new Vector3(-485,1520,1900)).add(target)
  c.lookAt(target)
  c.updateMatrixWorld()
  for(const z of [w<h?.96:.92,.67,.45]){
    c.zoom=z
    c.updateProjectionMatrix()
    const hull=[[-850,25,-750],[850,25,-750],[850,25,800],[-850,25,800]].map(x=>new Vector3(...x).project(c))
    for(const hour of [6,13,18,22]){
      env.hour.value=hour
      test.update(c,w,h)
      test.tick(c,12)
      texture??=gcVapour.value
      assert.equal(gcVapour.value,texture)
      assert.ok(test.visible&&plane.z>.62)
      assert.equal(plane.x,w/h)
      assert.equal(sun.z,lighting(hour).twilight)
      assert.equal(sun.w,lighting(hour).night)
      const r=Math.max(9,(.021+.008*p.z+.004*sun.z)*Math.min(1,w/h*1.48)*h)
      assert((1-sun.y)*h-r>=(w<=720?108:74)-.01,[w,h,z,hour,'header'])
      assert(sun.x*w-r>0&&sun.x*w+r<w)
      const x=(sun.x-.5)*w,y=(sun.y-.5)*h
      const gap=Math.max(...hull.map((a,i)=>{
        const b=hull[(i+1)%hull.length]
        const dx=(b.x-a.x)*w/2,dy=(b.y-a.y)*h/2
        return ((y-a.y*h/2)*dx-(x-a.x*w/2)*dy)/Math.hypot(dx,dy)
      }))
      minGap=Math.min(minGap,gap-r)
      assert(gap>=r,[w,h,z,hour,gap,r])
      poses++
    }
  }
  const yaw=p.x
  c.rotateY(.85)
  test.tick(c,19)
  assert.notEqual(p.x,yaw)
  const previous=p.y
  test.tick(c,24)
  assert(p.y>previous)
  c.zoom=2
  test.tick(c,25)
  assert(!test.visible)
  c.zoom=.45
  test.update(c,w,h,false)
  assert(!test.visible)
  test.update(new PerspectiveCamera(),w,h)
  assert(!test.visible)
  return c
}
let eye
for(const season of [0,1,2,3]){
  weights(season,env.seasons.value)
  eye=checkScreen(1280,720)
  for(const [w,h] of [[1450,900],[1070,740],[1030,680],[720,710],[768,1024],[844,390],[390,844]])checkScreen(w,h)
}
assert.equal(texture.image.data.length,256*256*4)
assert(texture.generateMipmaps)
const hist=new Uint32Array(3),bytes=texture.image.data
for(let i=0;i<bytes.length;i+=4)hist[bytes[i]<110?0:bytes[i]<150?1:2]++
assert(hist.every(v=>v>5000))
const media=globalThis.matchMedia
try{
  globalThis.matchMedia=()=>({matches:true})
  const reduced=overviewSky(env,true)
  reduced.update(eye,390,844)
  reduced.tick(eye,500)
  assert.equal(reduced.uniforms.gcSkyPhase.value.y,0)
  assert.equal(reduced.uniforms.gcSkyPhase.value.w,0)
  assert.deepEqual(reduced.uniforms.gcVapour.value.image.data,bytes)
}finally{
  if(media===undefined)delete globalThis.matchMedia
  else globalThis.matchMedia=media
}
assert(!skyFragment.includes('gl_FragDepth'))
console.log('Wide sky: projected district and header clearance, time, orbit, zoom, deterministic density, compact and reduced motion passed',{poses,minGap,hist})
