import {bannerFilm} from './film.js'
// The entry is part of the map document: opening any scene reuses the same
// downloaded city. A plain link still works before the module is available.
const el=id=>document.getElementById(id)
const root=document.documentElement
export const inIntro=()=>root.classList.contains('atEntry')
export function introduction(enter){
  const page=el('entry'),info=el('entryInfo'),progress=el('entryProgress')
  const title=el('entryTitle'),text=el('entryProgressText')
  const bar=progress.querySelector('progress')
  const film=bannerFilm(page,inIntro)
  function choose(button){
    const light=button.dataset.light
    page.dataset.period=light
    film.select(light)
    for(const node of page.querySelectorAll('[data-light]'))node.setAttribute('aria-pressed',String(button===node))
  }
  for(const button of page.querySelectorAll('[data-light]'))button.onclick=()=>choose(button)
  function about(keys){
    title.textContent=keys?'지도 조작법':'지도 정보'
    el('entryHelp').hidden=!keys
    el('entryAbout').hidden=keys
    info.showModal()
  }
  el('entryKeys').onclick=()=>about(true)
  el('aboutOpen').onclick=()=>about(false)
  info.addEventListener('click',event=>{
    if(event.target!==info)return
    const box=info.getBoundingClientRect()
    if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)info.close()
  })
  for(const link of page.querySelectorAll('[data-enter]'))link.onclick=e=>{
    if(e.metaKey||e.ctrlKey||e.altKey||e.shiftKey||e.button!==0)return
    e.preventDefault()
    if(info.open)info.close()
    root.classList.remove('atEntry')
    film.sync()
    const hour={day:13,dusk:18.84,night:20}[film.selected]??null
    enter(link.dataset.enter,new URL(link.href),hour)
  }
  function update(percent,retry){
    if(!inIntro())return
    if(Number.isFinite(percent)){
      bar.value=percent
      text.textContent=retry?'다시 받는 중':percent<100?'지도 준비 중 '+percent+'%':'건물과 도로 준비 중'
    }
  }
  function ready(){
    progress.dataset.ready='true'
    text.textContent='지도 준비 완료'
  }
  function show(){
    root.classList.add('atEntry')
    film.sync()
    page.scrollTop=0
    history.replaceState(null,'',location.pathname)
    page.querySelector('[data-enter=map]').focus({preventScroll:true})
  }
  return {update,ready,show,parallelReady:film.parallelReady}
}
