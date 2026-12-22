import {Color,Vector3,Vector4,MathUtils} from 'three'

// Illustrative light and foliage, not an ephemeris or weather feed.
export const seasons=['spring','summer','autumn','winter']
export const periods=['dawn','day','sunset','night']
export const hours=[6,13,18,22]
const seasonLabels=['봄','여름','가을','겨울']
const timeLabels=['새벽','낮','노을','밤']
const smooth=MathUtils.smoothstep
const wrap=(n,d)=>(n%d+d)%d
export function readClimate(params){
  const s=seasons.indexOf(params.get('season')),t=params.get('time')
  const hour=hours[periods.indexOf(t)]??(/^(?:[01]?\d|2[0-3])(?::[0-5]\d)?$/.test(t)?parseInt(t)+(Number(t.split(':')[1])||0)/60:13)
  return {season:s<0?1:s,hour,year:false,day:false}
}
export function advance(state,seconds){
  if(state.year)state.season=wrap(state.season+seconds/12,4)
  if(state.day)state.hour=wrap(state.hour+seconds*24/60,24)
}
export function weights(season,out=new Vector4()){
  const start=Math.floor(season),t=smooth(season-start,.70,1)
  out.set(0,0,0,0)
  out.setComponent(start,1-t)
  out.setComponent((start+1)%4,t)
  return out
}
export function lighting(hour){
  const noon=Math.abs(hour-12)
  const night=smooth(noon,5.15,7.65)
  const twilight=smooth(noon,3.35,5.9)*(1-smooth(noon,5.9,7.72))
  const sky=new Color(0xe5edf1).lerp(new Color(hour<12?0xf7cdac:0xffaf83),twilight)
    .lerp(new Color(0x09142b),night)
  const sun=new Color(0xfff2dc).lerp(new Color(0xff873e),twilight)
    .lerp(new Color(0x87afff),night)
  // Dawn from the east, evening from the west. Circle the sun out of
  // view at night and keep a faint cool fill for readable roof detail.
  const phase=MathUtils.clamp((hour-6)/12,0,1)
  const elevation=.36+.47*Math.sin(phase*Math.PI)
  const azimuth=1.49*Math.tanh((phase-.5)*7.7)
  const direction=new Vector3(-Math.sin(azimuth),Math.tan(elevation),Math.cos(azimuth))
    .normalize().lerp(new Vector3(-.44,.84,.32),night).normalize().multiplyScalar(1790)
  return {night,twilight,sky,sun,direction}
}
const pad=n=>String(n).padStart(2,'0')
export const minuteOfDay=hour=>wrap(Math.floor(hour*60+1e-6),1440)
export const clock=hour=>pad(Math.floor(minuteOfDay(hour)/60))+':'+pad(minuteOfDay(hour)%60)

export function climateControls(redraw,beforeOpen){
  const el=id=>document.getElementById(id)
  const button=el('climateToggle'),panel=el('climatePanel'),slider=el('skyHour')
  const options=[...panel.querySelectorAll('[data-season]')]
  const times=[...panel.querySelectorAll('[data-hour]')]
  const state=readClimate(new URLSearchParams(location.search))
  const weatherNames={clear:'맑음',rain:'비',snow:'눈',fog:'안개'}
  const weatherInput=new URLSearchParams(location.search).get('weather')
  let weather=Object.hasOwn(weatherNames,weatherInput)?weatherInput:'clear'
  const weatherButtons=[...(el('weatherRow').querySelectorAll?.('[data-weather]')??[])]
  const uniforms={weather:{value:new Vector3()},hour:{value:state.hour},seasons:{value:weights(state.season)},night:{value:0},twilight:{value:0},lamps:{value:1}}
  const schedules=Array.from(el('dailyPresets').querySelectorAll?.('[data-clock]')??[])
  let active=false,timer,previous=0
  function chooseHour(hour){
    state.hour=hour
    state.day=false
    manual()
  }
  for(const b of schedules)b.onclick=()=>chooseHour(Number(b.dataset.clock))
  function report(stats){
    const text='보행자 '+stats.people+'명 · 차량 '+stats.vehicles+'대'
    const field=el('activityCount')
    if(field.textContent!==text)field.textContent=text
  }
  uniforms.report=report
  function display(){
    const light=lighting(state.hour)
    uniforms.weather.value.set(Number(weather==='rain'),Number(weather==='snow'),Number(weather==='fog'))
    for(const b of weatherButtons)b.setAttribute('aria-pressed',String(b.dataset.weather===weather))
    uniforms.hour.value=state.hour
    uniforms.night.value=light.night
    uniforms.twilight.value=light.twilight
    weights(state.season,uniforms.seasons.value)
    const s=Math.floor(state.season+.15)%4
    const h=state.hour
    const minute=minuteOfDay(h)
    const index=minute<300||minute>=1170?3:minute<480?0:minute<990?1:2
    const text=clock(h)
    const note=h>=6.5&&h<9.75?'출근길에는 업무시설 방향 차량이 늘어납니다.':
      h>=11.3&&h<13.75?'점심에는 상가와 산책로에 보행자가 늘어납니다.':
      h>=16.5&&h<20?'퇴근길에는 업무시설에서 나오는 차량이 늘어납니다.':
      h>=22||h<5?'심야에는 차량과 보행자가 줄어듭니다.':'시간을 바꾸면 모의 교통량이 차례로 변합니다.'
    el('activityNote').textContent=note
    for(const b of schedules)b.setAttribute('aria-pressed',String(Number(b.dataset.clock)*60===minute))
    el('skyLabel').textContent=seasonLabels[s]+' · '+timeLabels[index]
    el('skyClock').textContent=text
    button.dataset.period=periods[index]
    button.title='계절과 시간 · '+seasonLabels[s]+' '+text+' · '+weatherNames[weather]
    button.dataset.auto=String(state.day||state.year)
    el('skySeason').textContent=seasonLabels[s]
    el('skyReadout').textContent=text
    slider.value=String(minuteOfDay(h))
    slider.setAttribute('aria-valuetext',text)
    options.forEach((b,i)=>b.setAttribute('aria-pressed',String(s===i)))
    times.forEach((b,i)=>b.setAttribute('aria-pressed',String(index===i)))
    el('yearCycle').checked=state.year
    el('dayCycle').checked=state.day
    document.body.classList.toggle('afterDark',active&&light.night>.57)
  }
  function setQuery(url){
    if(weather==='clear')url.searchParams.delete('weather')
    else url.searchParams.set('weather',weather)
    if(!state.year&&state.season!==1)url.searchParams.set('season',seasons[Math.floor(state.season+.15)%4])
    else url.searchParams.delete('season')
    if(!state.day&&state.hour!==13)url.searchParams.set('time',clock(state.hour))
    else url.searchParams.delete('time')
    return url
  }
  function schedule(){
    clearTimeout(timer)
    previous=performance.now()
    if(active&&!document.hidden&&(state.year||state.day))timer=setTimeout(tick,350)
  }
  function tick(){
    const then=previous,now=performance.now()
    const prevSeason=state.season
    advance(state,Math.min(1,(now-then)/1000))
    // Holding a season requires no full city draw until the blend begins.
    if(state.day||prevSeason%1>=.70||state.season%1>=.70||Math.floor(prevSeason)!==Math.floor(state.season)){
      display()
      redraw()
    }
    schedule()
  }
  function manual(){
    display()
    history.replaceState(null,'',setQuery(new URL(location.href)))
    schedule()
    redraw()
  }
  function open(visible){
    if(visible)beforeOpen()
    panel.hidden=!visible
    button.setAttribute('aria-expanded',String(visible))
  }
  button.onclick=()=>open(panel.hidden)
  el('climateClose').onclick=()=>{open(false);button.focus()}
  document.addEventListener('pointerdown',e=>{
    if(!panel.hidden&&!panel.contains(e.target)&&!button.contains(e.target))open(false)
  })
  document.addEventListener('visibilitychange',schedule)
  options.forEach((b,i)=>b.onclick=()=>{state.season=i;state.year=false;manual()})
  times.forEach((b,i)=>b.onclick=()=>{state.hour=hours[i];state.day=false;manual()})
  slider.oninput=()=>{state.hour=slider.valueAsNumber/60;state.day=false;manual()}
  el('yearCycle').onchange=e=>{
    state.year=e.target.checked
    state.season=Math.floor(state.season+.15)%4
    manual()
  }
  el('dayCycle').onchange=e=>{state.day=e.target.checked;manual()}
  function chooseWeather(value){
    if(!Object.hasOwn(weatherNames,value))return
    weather=value
    manual()
  }
  for(const b of weatherButtons)b.onclick=()=>chooseWeather(b.dataset.weather)
  el('climateReset').onclick=()=>{weather='clear';Object.assign(state,{hour:13,season:1,year:false,day:false});manual()}
  display()
  return {uniforms,state,setQuery,chooseHour,chooseWeather,get weather(){return weather},
    preview(hour){
      state.hour=hour
      state.day=state.year=false
      clearTimeout(timer)
      display()
    },
    restore(saved){
      Object.assign(state,saved)
      display()
      schedule()
    },close:()=>open(false),get opened(){return !panel.hidden},
    show(on){
      if(on===active)return
      active=on
      button.hidden=!active
      if(!on)open(false)
      display()
      schedule()
    }}
}
