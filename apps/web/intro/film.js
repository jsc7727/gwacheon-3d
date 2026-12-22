// These cues are offsets in the actual 24 fps banner edit. Keep a working
// still image while the separate film host is unavailable or video is off.
const host='https://jsc7727.github.io/gwacheon-3d/'
const uhd=host+'gwacheon-seasons-4k.mp4'
const hd=host+'gwacheon-seasons-1080p.mp4'
const cues=[
  [0,'도시 전경','day'],[4.7,'거리로 확대','day'],[8,'봄 · 낮','day'],
  [10.8,'여름 · 낮','day'],[12.34,'여름 · 비','day'],[15.08,'가을 · 노을','dusk'],
  [18.34,'겨울 · 눈','day'],[21.04,'겨울 · 밤','night'],[23.68,'도시 전경','day']
]
export function bannerFilm(section,active){
  const media=document.getElementById('entryFilm')
  const button=document.getElementById('filmToggle')
  const name=document.getElementById('filmScene')
  const lights=[...section.querySelectorAll('[data-light]')]
  const reduce=matchMedia('(prefers-reduced-motion: reduce)')
  const connection=navigator.connection
  const conserve=()=>connection?.saveData||/2g/.test(connection?.effectiveType)
  const preferred=()=>!conserve()&&media.canPlayType('video/mp4; codecs="avc1.640033"')?uhd:hd
  let wanted=!reduce.matches&&!conserve(),selected=null,showing=false
  let generation=0
  // During the first zoom the video and the three largest city files used
  // to compete for bandwidth. Keep one city transfer running immediately.
  let buffering=wanted&&active()&&!document.hidden
  let release,startTimer,limitTimer
  const parallelReady=buffering?new Promise(resolve=>{release=resolve}):null
  function releaseCity(){
    buffering=false
    clearTimeout(startTimer)
    clearTimeout(limitTimer)
    media.removeEventListener('progress',checkBuffer)
    release?.()
    release=null
  }
  function begin(){
    if(!buffering)return
    buffering=false
    clearTimeout(startTimer)
    sync()
  }
  function checkBuffer(){
    const ranges=media.buffered
    if(!ranges.length)return
    const ahead=ranges.end(0)-media.currentTime
    if(ahead>=3)begin()
    if(ahead>=6)releaseCity()
  }
  if(buffering){
    media.preload='auto'
    media.addEventListener('progress',checkBuffer)
    // Some browsers only preload metadata until play() is called.
    startTimer=setTimeout(begin,3200)
    limitTimer=setTimeout(releaseCity,11000)
  }
  function display(){
    const t=media.currentTime
    const cue=cues.findLast(([start])=>start<=t)??cues[0]
    const current=showing?cue[2]:section.dataset.period
    const playing=showing&&!media.paused
    const action=playing?'배너 영상 일시정지':'배너 영상 재생'
    const title=showing?cue[1]:'영상 보기'
    if(name.textContent!==title)name.textContent=title
    button.dataset.playing=String(playing)
    button.title=action
    button.setAttribute('aria-label',action)
    button.style.setProperty('--played',(media.duration?t/media.duration*360:0)+'deg')
    for(const el of lights)el.setAttribute('aria-pressed',String(el.dataset.light===current))
  }
  function reveal(value){
    showing=value
    section.classList.remove('filmWaiting')
    section.classList.toggle('filmVisible',value)
    display()
  }
  function load(url){
    generation++
    section.classList.add('filmWaiting')
    media.poster=new URL('./start.webp',import.meta.url).href
    media.src=url
  }
  function failed(){
    releaseCity()
    const retry=wanted&&media.src===uhd&&active()&&!document.hidden
    reveal(false)
    if(retry){
      load(hd)
      sync()
    }else wanted=false
  }
  function sync(){
    if(!wanted||!active()||document.hidden){
      releaseCity()
      media.pause()
      if(!wanted)section.classList.remove('filmWaiting')
      display()
      return
    }
    if(!media.hasAttribute('src')||media.error)load(preferred())
    if(buffering)return
    const request=generation
    media.muted=true
    media.play().catch(err=>{
      // A failed decoder can fire both error and a rejected play promise.
      if(request!==generation||err.name==='AbortError'||!active()||document.hidden)return
      if(err.name==='NotSupportedError')return failed()
      releaseCity()
      wanted=false
      reveal(false)
    })
  }
  function select(period){
    releaseCity()
    const time={day:2.45,dusk:16.7,night:22.55}[period]
    selected=period
    wanted=false
    media.pause()
    if(showing&&media.readyState>=1&&!media.error)media.currentTime=time
    else reveal(false)
    display()
  }
  media.addEventListener('playing',()=>{
    if(!wanted||!active()||document.hidden)return sync()
    reveal(true)
  })
  media.addEventListener('error',()=>{if(media.error)failed()})
  for(const event of ['timeupdate','seeked','pause'])media.addEventListener(event,display)
  button.onclick=()=>{
    releaseCity()
    if(media.paused){wanted=true;selected=null}
    else wanted=false
    sync()
  }
  reduce.addEventListener('change',()=>{
    if(reduce.matches){wanted=false;sync();reveal(false)}
  })
  document.addEventListener('visibilitychange',sync)
  window.addEventListener('pagehide',()=>media.pause())
  window.addEventListener('pageshow',sync)
  sync()
  return {sync,select,parallelReady,get selected(){return selected}}
}
