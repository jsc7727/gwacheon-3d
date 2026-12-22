import {clock} from '../climate.js'

// Share the map's preset hours. The selected time is held in street view
// while vehicles, lights and pedestrians continue on their simulation clock.
export function streetTimePicker(climate,apply){
  const root=document.getElementById('streetTimes')
  const trigger=document.getElementById('streetClock')
  const label=trigger.querySelector('span')
  const panel=document.getElementById('streetPeriods')
  const items=[...document.querySelectorAll('#dailyPresets button')].map(source=>{
    const button=source.cloneNode(true)
    button.onclick=()=>{
      close()
      const h=Number(button.dataset.clock)
      if(h!==climate.state.hour||climate.state.day)apply(h)
      sync()
    }
    panel.append(button)
    return button
  })
  const weather=[...document.querySelectorAll('#weatherRow button')].map(source=>{
    const button=source.cloneNode(true)
    button.onclick=()=>{
      climate.chooseWeather(button.dataset.weather)
      close()
      sync()
    }
    panel.append(button)
    return button
  })
  function sync(){
    for(const b of weather)b.setAttribute('aria-pressed',String(b.dataset.weather===climate.weather))
    label.textContent=clock(climate.state.hour)
    trigger.dataset.night=String(climate.uniforms.night.value>.45)
    trigger.setAttribute('aria-label','거리 시간대 · '+label.textContent)
    for(const button of items)button.setAttribute('aria-pressed',String(climate.state.hour===Number(button.dataset.clock)))
  }
  function close(){
    panel.hidden=true
    trigger.setAttribute('aria-expanded','false')
  }
  trigger.onclick=()=>{
    panel.hidden=!panel.hidden
    trigger.setAttribute('aria-expanded',String(!panel.hidden))
  }
  document.addEventListener('pointerdown',e=>{if(!panel.hidden&&!root.contains(e.target))close()},true)
  return {start(){sync();root.hidden=false},stop(){close();root.hidden=true},
    key(event){
      if(panel.hidden)return false
      if(['KeyC','KeyG','KeyM'].includes(event.code))close()
      if(event.code==='Escape'){event.preventDefault();close();trigger.focus();return true}
      return false
    }}
}
