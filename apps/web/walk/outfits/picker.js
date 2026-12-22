import {fit} from './casual.js'
import './picker.css'

const names={E:'데님 셔츠',F:'레몬 카디건',G:'스트라이프'}
const storage='gwacheon.walker.outfit'
function preferred(){
  try{
    const code=localStorage.getItem(storage)
    if(Object.hasOwn(names,code))return code
  }catch{}
  return 'E'
}

// Character choice replaces only the visual child. The Rapier capsule,
// position, navigation target and controls live on the parent simulator.
export function outfitPicker(make,people,onPick){
  const root=document.getElementById('wardrobe')
  const toggle=document.getElementById('chooseOutfit')
  const panel=document.getElementById('outfits')
  const choices=[...panel.querySelectorAll('[data-suit]')]
  const cache=new Map()
  const physics=document.getElementById('clothPhysics')
  const textile=document.getElementById('clothMaterial')
  let current,enabled=true
  function apply(){
    current.cloth.enabled=enabled
    physics.setAttribute('aria-pressed',String(enabled))
    physics.textContent=enabled?'옷감 물리 켜짐':'옷감 물리 꺼짐'
    const [shirt,pants]=current.cloth.panels
    textile.textContent=shirt.material.name+' 상의 · '+pants.material.name+' 바지'
  }
  physics.onclick=()=>{enabled=!enabled;apply()}
  function choose(code){
    let actor=cache.get(code)
    if(!actor){
      actor=fit(make(),code)
      // The sun's large static shadow map is only refreshed every 39 metres.
      // Use the existing moving contact shadow under the shoes instead of
      // leaving a silhouette baked on the ground as the character walks.
      actor.group.traverse(o=>{if(o.isMesh)o.castShadow=false})
      cache.set(code,actor)
    }
    if(current!==actor){
      current?.group.removeFromParent()
      current=actor
      people.add(actor.group)
      current.cloth.reset()
      apply()
    }
    toggle.dataset.suit=code
    toggle.title='인물 선택 · '+code+' '+names[code]+' (C)'
    toggle.setAttribute('aria-label',toggle.title)
    for(const button of choices)button.setAttribute('aria-pressed',String(button.dataset.suit===code))
  }
  function open(show){
    panel.hidden=!show
    toggle.setAttribute('aria-expanded',String(show))
    if(show)panel.querySelector('[aria-pressed=true]').focus({preventScroll:true})
  }
  choose(preferred())
  for(const button of choices){
    button.onclick=()=>{
      choose(button.dataset.suit)
      try{localStorage.setItem(storage,button.dataset.suit)}catch{}
      open(false)
      onPick()
      toggle.blur()
    }
  }
  toggle.onclick=()=>open(panel.hidden)
  document.getElementById('outfitClose').onclick=()=>open(false)
  document.addEventListener('pointerdown',e=>{
    if(!panel.hidden&&!root.contains(e.target))open(false)
  },true)
  root.addEventListener('keydown',event=>{
    if(!['ArrowLeft','ArrowRight'].includes(event.code)||panel.hidden)return
    event.preventDefault()
    const index=choices.indexOf(document.activeElement)
    choices[(index+(event.code==='ArrowRight'?1:2))%3].focus()
  })
  return {
    get actor(){return current},
    get style(){return 'EFG'.indexOf(toggle.dataset.suit)},
    close:()=>open(false),
    key(event){
      if(event.code==='KeyC'){
        if(!event.repeat)open(panel.hidden)
        event.preventDefault()
        return true
      }
      if(panel.hidden)return event.target===toggle&&event.code==='Space'
      if(event.code==='Escape'){
        event.preventDefault()
        open(false)
        toggle.focus({preventScroll:true})
      }else if(!['Tab','Space','Enter','ArrowLeft','ArrowRight'].includes(event.code)){
        open(false)
        return false
      }
      return true
    }
  }
}
