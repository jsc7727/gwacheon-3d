// Run with node apps/web/climate-check.mjs. No browser, model, or timers.
import assert from 'node:assert/strict'
import {Vector4} from 'three'
import {advance,climateControls,clock,hours,lighting,minuteOfDay,periods,readClimate,seasons,weights} from './climate.js'

const read=query=>readClimate(new URLSearchParams(query))
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`)
const base={season:1,hour:13,year:false,day:false}
assert.deepEqual(read(''),base)
assert.deepEqual(seasons,['spring','summer','autumn','winter'])
assert.deepEqual(periods,['dawn','day','sunset','night'])
assert.deepEqual(hours,[6,13,18,22])
for(const [i,season] of seasons.entries()){
  for(const [j,time] of periods.entries()){
    assert.deepEqual(read({season,time}),{...base,season:i,hour:hours[j]})
  }
}
for(const time of ['','-1','24','24:00','4:60','12:3','12pm','10:00:00','Infinity','1.25']){
  assert.deepEqual(read({time,season:'winter'}),{...base,season:3},time)
}
for(const [time,hour] of [['0',0],['00:00',0],['7:05',7+5/60],['09',9],['23:59',24-1/60]]){
  assert.deepEqual(read({time,season:'invalid'}),{...base,hour})
}
for(let m=0;m<1440;m++){
  const text=String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')
  assert.equal(minuteOfDay(m/60),m)
  assert.equal(clock(m/60),text)
  assert.equal(minuteOfDay(read({time:text}).hour),m)
}
assert.equal(clock(8-1e-12),'08:00')
assert.equal(clock(8-1/3600),'07:59')
assert.equal(clock(24-1e-12),'00:00')
assert.equal(minuteOfDay(24-1e-12),0)
assert.equal(minuteOfDay(48),0)
assert.equal(minuteOfDay(-1/60),1439)
const cycle=read('season=winter&time=23%3A30')
advance(cycle,1000)
assert.deepEqual(cycle,{...base,season:3,hour:23.5})
cycle.day=true
advance(cycle,1.25)
assert.equal(cycle.hour,0)
assert.equal(cycle.season,3)
cycle.day=false
cycle.year=true
advance(cycle,12)
assert.equal(cycle.season,0)
assert.equal(cycle.hour,0)
cycle.day=true
advance(cycle,240*50+4)
near(cycle.season,1/3)
near(cycle.hour,1.6)
const split={...cycle}
for(let i=0;i<2400;i++)advance(split,.1)
near(cycle.season,split.season)
near(cycle.hour,split.hour)

const out=new Vector4()
for(let i=0;i<4;i++){
  const next=(i+1)%4
  assert.deepEqual(weights(i).toArray(),seasons.map((_,j)=>+(i===j)))
  assert.deepEqual(weights(i+.5),weights(i))
  near(weights(i+.85).getComponent(next),.5)
  near(weights(i+.999999).getComponent(next),1)
  let last=0
  for(let step=0;step<100;step++){
    assert.equal(weights(i+step/100,out),out)
    const v=out.toArray()
    assert.ok(v.every(c=>c>=0&&c<=1))
    near(v[i]+v[next],1)
    assert.ok(v[next]>=last)
    last=v[next]
  }
}
assert.equal(lighting(0).night,1)
assert.equal(lighting(12).night,0)
near(lighting(0).direction.distanceTo(lighting(24).direction),0)
assert.deepEqual(lighting(0).sky,lighting(24).sky)
assert.deepEqual(lighting(0).sun,lighting(24).sun)
assert.ok(lighting(6).direction.x>0&&lighting(18).direction.x<0)
assert.ok(lighting(6).twilight>.9&&lighting(18).twilight>.9)
let previous=lighting(0).direction
for(let m=0;m<=1440;m++){
  const {sky,sun,night,twilight,direction}=lighting(m/60)
  assert.ok([night,twilight,...sky.toArray(),...sun.toArray()].every(x=>x>=0&&x<=1))
  near(direction.length(),1790)
  assert.ok(direction.y>0&&previous.angleTo(direction)<Math.PI/90,`light discontinuity at minute ${m}`)
  previous=direction
}

// Plain event targets exercise the real switches. Keep the page hidden so
// the two clocks only advance when the test explicitly steps them.
const target=()=>({dataset:{},setAttribute(k,v){this[k]=v}})
const buttons=seasons.map(target),times=hours.map(target)
const controls={climatePanel:{querySelectorAll:key=>key==='[data-season]'?buttons:times}}
globalThis.document={hidden:true,addEventListener(){},body:{classList:{toggle(){}}},
  getElementById:id=>controls[id]??=target()}
globalThis.location=new URL('https://example.test/?bridge=galhyeon&season=winter&time=00:00')
globalThis.history={replaceState(_,title,url){globalThis.location=url}}
const ui=climateControls(()=>{},()=>{})
ui.show(true)
const toggle=(key,checked)=>controls[key].onchange({target:{checked}})
toggle('yearCycle',true)
toggle('dayCycle',true)
advance(ui.state,2)
buttons[2].onclick()
assert.equal(ui.state.year,false)
assert.equal(ui.state.day,true)
assert.equal(ui.state.season,2)
near(ui.state.hour,.8)
toggle('yearCycle',true)
times[3].onclick()
assert.equal(ui.state.year,true)
assert.equal(ui.state.day,false)
assert.equal(ui.state.hour,22)
toggle('dayCycle',true)
controls.skyHour.valueAsNumber=0
controls.skyHour.oninput()
assert.deepEqual(ui.state,{...base,year:true,season:2,hour:0})
toggle('dayCycle',true)
for(let i=0;i<600;i++)advance(ui.state,.1)
toggle('dayCycle',false)
assert.equal(controls.skyReadout.textContent,'00:00')
assert.equal(controls.skyHour.value,'0')
assert.equal(location.searchParams.get('time'),'00:00')
for(const [minute,period] of [[300,'dawn'],[480,'day'],[990,'sunset'],[1170,'night']]){
  ui.state.hour=minute/60-1e-12
  toggle('dayCycle',false)
  assert.equal(controls.climateToggle.dataset.period,period)
  assert.equal(controls.skyHour.value,String(minute))
  assert.equal(controls.skyClock.textContent,clock(minute/60))
}
controls.climateReset.onclick()
assert.deepEqual(ui.state,base)
assert.equal(location.search,'?bridge=galhyeon')
console.log('Climate: query parsing, midnight, season blends, independent cycles, reset and 1440 sun steps passed')
