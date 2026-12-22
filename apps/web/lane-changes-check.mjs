// Offline. Compare the animated body with the original bridge pier frames,
// including their skew and transverse slope, independently of lane samples.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {bridgeRoutes,pose} from './overview-motion.js'
import {motorwayDay,demandClock} from './day-pattern.js'
import {laneChanges} from './lane-changes.js'

const file='../blender/review-queue/infrastructure/galhyeon-whole/r1/metadata.json'
const {fit:{piers}}=JSON.parse(readFileSync(new URL(file,import.meta.url)))
assert.equal(piers.length,14)
function section(x,y){
  const side=p=>(x-p.centre[0])*p.across[1]-(y-p.centre[1])*p.across[0]
  const k=piers.findIndex(p=>side(p)>=0)
  assert.ok(k>0)
  const a=piers[k-1],b=piers[k]
  const dx=b.centre[0]-a.centre[0],dy=b.centre[1]-a.centre[1]
  const wx=b.across[0]-a.across[0],wy=b.across[1]-a.across[1]
  let f=0,width
  for(let j=0;j<4;j++){
    const ax=a.across[0]+f*wx,ay=a.across[1]+f*wy
    const u=x-a.centre[0]-f*dx,v=y-a.centre[1]-f*dy
    f-=(u*ay-v*ax)/(dy*ax-dx*ay+u*wy-v*wx)
    width=(u*ax+v*ay)/(ax*ax+ay*ay)
  }
  assert.ok(f>=-1e-5&&f<1.00001)
  return {width,z:a.crownZ+f*(b.crownZ-a.crownZ)-.02*(Math.abs(width)-.95)}
}

const routes=bridgeRoutes(),demand=demandClock(8)
const tick=motorwayDay(routes,demand.current),change=laneChanges(routes)
const starts={Seongnam2:0,Anyang2:0,Seongnam3:0,Anyang3:0},returns={...starts},visible={...starts}
const crossing=new Set(),decisionPoints=new Set()
const slots=routes.map(route=>Array.from({length:route.count},()=>({})))
let sourceGap=Infinity,thirdGap=Infinity,hidden=0
let samples=0,minLine=Infinity,minWall=Infinity,minGap=Infinity,maxHeight=0,maxStep=0,maxYaw=0
for(let i=0;i<=6400;i++){
  crossing.clear()
  const time=i*.05
  demand.advance(time,[8,2,18,12,8][Math.floor(time/70)])
  tick(time)
  change.advance(time)
  for(const [n,route] of routes.entries()){
    for(const [j,out] of slots[n].entries()){
      const {x,z,yaw,travel,indicator}=out
      pose(route,route.clock,j,out)
      const originalX=out.x
      change.adjust(route,j,out)
      if(route.path.lane===1||out.travel<552||out.travel>=(route.path.lane===2?768:740)){
        assert.equal(out.x,originalX)
        assert.equal(out.indicator,0)
        continue
      }
      if(out.indicator!==indicator){
        if(out.indicator===-1){
          const key=route.path.direction+route.path.lane
          starts[key]++
          if(i)decisionPoints.add(Math.round(out.travel))
          if(route.flow[j].alpha>.5)visible[key]++
        }
        if(out.indicator===1)returns[route.path.direction+route.path.lane]++
      }
      if(travel!==undefined){
        maxStep=Math.max(maxStep,Math.hypot(x-out.x,z-out.z))
        maxYaw=Math.max(maxYaw,Math.abs(yaw-out.yaw))
      }
      if(out.x===originalX)continue
      if(route.flow[j].alpha===0)hidden++
      crossing.add(out)
      samples++
      const sign=route.path.direction==='Seongnam'?1:-1
      const centre=section(out.x,-out.z)
      maxHeight=Math.max(maxHeight,Math.abs(centre.z+.014-out.y))
      const fx=Math.sin(out.yaw),fy=-Math.cos(out.yaw)
      assert.ok(fx*sign>0&&Math.abs(out.grade)<.035)
      // 4.6 x 1.86 m plus 16 cm on every side. Stay within the two permitted lanes.
      const shift=(route.path.lane-2)*3.6
      for(const s of [-2.46,2.46])for(const w of [-1.09,1.09]){
        const edge=section(out.x+fx*s+fy*w,-out.z+fy*s-fx*w).width*sign
        minLine=Math.min(minLine,edge-1.575-shift,8.625+shift-edge)
        minWall=Math.min(minWall,edge-.43,15.08-edge)
      }
      if(i%35===0){
        tick(time)
        change.advance(time)
        const repeated=pose(route,route.clock,j,{})
        change.adjust(route,j,repeated)
        assert.deepEqual(repeated,out)
      }
    }
  }
  for(const [n,r] of routes.entries()){
    if(r.path.lane===1)continue
    const target=routes.findIndex(v=>v.path.direction===r.path.direction&&v.path.lane===r.path.lane-1)
    const outer=routes.findIndex(v=>v.path.direction===r.path.direction&&v.path.lane===(r.path.lane===2?3:1))
    for(const p of slots[n]){
      if(!crossing.has(p))continue
      // Include every inner-lane slot even when its demand alpha is zero.
      for(const q of slots[n])if(p!==q)sourceGap=Math.min(sourceGap,Math.hypot(p.x-q.x,p.z-q.z))
      for(const q of slots[outer])thirdGap=Math.min(thirdGap,Math.hypot(p.x-q.x,p.z-q.z))
      for(const q of slots[target])minGap=Math.min(minGap,Math.hypot(p.x-q.x,p.z-q.z))
    }
  }
}
// Drivers facing different predicted gaps must not all signal at the
// same fixed point. Rounding removes one simulation step of jitter.
assert.ok(decisionPoints.size>=4,'No variation in lane change timing')
console.log({starts,visible,returns,samples,hidden,sourceGap,thirdGap,minLine,minWall,minGap,maxHeight,maxStep,maxYaw,decisionPoints})
assert.ok(Object.values(starts).every(x=>x>3)&&Object.values(returns).every(x=>x>3))
assert.ok(Object.values(visible).every(x=>x>0))
assert.ok(hidden>0&&sourceGap>55&&thirdGap>3.4)
assert.ok(samples>1000&&minLine>.35&&minWall>1.45&&minGap>13.5)
assert.ok(maxHeight<.015&&maxStep<1.1&&maxYaw<.04)
