// GBIS reports stops and the order in which a route serves them. No inferred
// route polylines, timetables, or links between a moving example and a bus ID.
import {Vector3} from 'three'
import data from './overview-buses.json' with {type:'json'}

const routes=new Map(data.routes.map(r=>[r.id,r]))
const stops=new Map(data.stops.map(s=>[s.id,s]))
const all=[...routes.values()].sort((a,b)=>a.no.localeCompare(b.no,'ko',{numeric:true}))
const norm=v=>String(v).replace(/[\s.·]/g,'').toLowerCase()
function button(label,fn){
  const el=document.createElement('button')
  el.textContent=label
  el.onclick=fn
  return el
}

export function busGuide(camera,focus,close){
  const box=document.getElementById('busGuide'),pins=document.getElementById('busPins')
  const filter=document.getElementById('busFilter'),list=document.getElementById('busList')
  const heading=document.getElementById('busHeading'),desc=document.getElementById('busDesc')
  const back=document.getElementById('busBack')
  document.getElementById('busDate').textContent=data.asOf+' 기준'
  document.getElementById('busClose').onclick=close
  let selected,active
  const markers=new Map()
  for(const s of data.stops){
    const pin=button('',()=>chooseStop(s))
    pin.title=s.name+' · '+s.ars
    pin.setAttribute('aria-label',pin.title)
    pin.className='busPin'
    const tag=document.createElement('span')
    tag.textContent=s.name
    pin.append(tag)
    pins.append(pin)
    markers.set(s.id,{pin,point:new Vector3(s.x,s.z+.35,-s.y)})
  }

  function update(){
    if(box.hidden)return
    const pos=new Vector3()
    for(const [key,{pin,point}] of markers){
      if(active&&!active.stops.includes(key)){pin.hidden=true;continue}
      pos.copy(point).project(camera)
      pin.hidden=Math.abs(pos.x)>1||Math.abs(pos.y)>1||Math.abs(pos.z)>1
      if(pin.hidden)continue
      pin.style.left=(pos.x+1)*50+'%'
      pin.style.top=(1-pos.y)*50+'%'
      pin.classList.toggle('current',selected?.id===key)
    }
  }
  function address(){
    const url=new URL(location.href)
    url.searchParams.set('overview','bus')
    for(const [key,obj] of [['route',active],['stop',selected]]){
      if(obj)url.searchParams.set(key,obj.id)
      else url.searchParams.delete(key)
    }
    history.replaceState(null,'',url)
  }
  function chooseStop(s){
    selected=s
    address()
    focus(s)
    fill()
  }
  function chooseRoute(r){
    active=r
    selected=null
    filter.value=''
    address()
    focus(null,r.stops.map(k=>stops.get(k)))
    fill()
  }
  function row(label,note,fn){
    const item=button(label,fn)
    const sub=document.createElement('small')
    sub.textContent=note
    item.append(sub)
    list.append(item)
  }
  function routeButton(r){
    const item=button(r.no,()=>chooseRoute(r))
    item.title=r.from&&r.to?r.from+' ↔ '+r.to:r.no+'번'
    item.setAttribute('aria-label',r.no+'번 경유 정류장')
    return item
  }
  function fill(){
    const q=norm(filter.value)
    filter.hidden=!!(active||selected)
    back.hidden=!filter.hidden
    list.replaceChildren()
    if(selected){
      heading.textContent=selected.name
      desc.textContent='정류장 '+(selected.ars||selected.id)+' · 경유 '+selected.routes.length+'개 노선'
      list.append(...selected.routes.map(id=>routeButton(routes.get(id))))
    }else if(active){
      heading.textContent=active.no+'번'
      desc.textContent=(active.from&&active.to?active.from+' ↔ '+active.to+' · ':'')+'지도 안 경유 순서'
      active.stops.forEach((id,i)=>{
        const s=stops.get(id)
        row(active.seq[i]+'   '+s.name,s.ars||s.id,()=>chooseStop(s))
      })
    }else{
      heading.textContent='경기버스'
      desc.textContent='정류장 '+stops.size+'곳 · 노선 '+routes.size+'개'
      const lines=all.filter(r=>!q||norm(r.no+'번').includes(q))
      list.append(...lines.map(routeButton))
      for(const s of data.stops){
        if(q&&!norm(s.name+s.ars).includes(q)&&!lines.some(r=>r.stops.includes(s.id)))continue
        row(s.name,(s.ars||s.id)+' · '+s.routes.map(id=>routes.get(id).no).join(', '),()=>chooseStop(s))
      }
      if(!list.childElementCount)list.textContent='일치하는 정류장이나 노선이 없습니다.'
    }
    list.scrollTop=0
    update()
  }
  filter.oninput=fill
  filter.onkeydown=e=>{
    if(e.isComposing)return
    if(e.key==='Enter')list.querySelector('button')?.click()
    if(e.key==='Escape'){e.stopPropagation();close()}
  }
  back.onclick=()=>{
    if(selected)selected=null
    else active=null
    filter.value=''
    address()
    focus(null,active?.stops.map(key=>stops.get(key))||data.stops)
    fill()
  }
  return {
    update,
    get visible(){return !box.hidden},
    open(params){
      box.hidden=pins.hidden=false
      filter.value=''
      active=routes.get(params?.get('route'))
      selected=stops.get(params?.get('stop'))
      if(active&&selected&&!active.stops.includes(selected.id))active=null
      address()
      focus(selected,active?.stops.map(k=>stops.get(k))||data.stops)
      fill()
    },
    hide(){
      if(box.hidden)return
      box.hidden=pins.hidden=true
      selected=active=null
      address()
    }
  }
}
