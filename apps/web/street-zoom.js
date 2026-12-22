// The camera measures horizontal span in metres. Use the same threshold
// for all four gestures and the visual cue, including portrait layouts.
export function streetScale(width,zoom,viewport){
  const limit=Math.min(52,viewport*.079)
  const span=width/zoom
  const progress=Math.max(0,Math.min(1,Math.log(zoom)/Math.log(width/limit)))
  return {enter:span<=limit,preload:span<190,near:span<=limit*3.5,progress}
}

export function zoomGuide(element,button){
  const message=element.querySelector('span')
  let timer,discovered=false,previous=0,enabled=false

  function hide(){
    clearTimeout(timer)
    element.hidden=true
  }
  function sync(available,zoom){
    if(!available||zoom<previous)hide()
    previous=zoom
    if(enabled===available)return
    enabled=available
    if(enabled)button.setAttribute('aria-describedby','streetDescription')
    else button.removeAttribute('aria-describedby')
    button.title=enabled?'확대 · 길을 계속 확대하면 거리뷰가 열립니다':'확대'
  }
  function show({near,progress}){
    // Introduce the gesture once and remind the visitor near the street.
    // Do not repeatedly announce each wheel tick to a screen reader.
    if(discovered&&element.hidden&&!near)return
    discovered=true
    const label=near?'조금 더 확대하면 거리뷰가 열립니다':'길을 계속 확대하면 거리뷰가 열립니다'
    if(message.textContent!==label)message.textContent=label
    element.style.setProperty('--toward-street',String(progress))
    element.hidden=false
    clearTimeout(timer)
    timer=setTimeout(hide,near?4200:3200)
  }
  return {sync,show,hide}
}
