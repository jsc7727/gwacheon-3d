// Short, local mono samples. All frequencies and levels are illustrative.
// Nothing is allocated in Web Audio until the listener presses the button.
function sample(ctx,seconds,fill){
  const buffer=ctx.createBuffer(1,Math.round(seconds*ctx.sampleRate),ctx.sampleRate)
  const data=buffer.getChannelData(0)
  for(let i=0;i<data.length;i++)data[i]=fill(i/ctx.sampleRate,Math.random()*2-1)
  return buffer
}

function pavement(ctx,heavy){
  const decay=heavy?16:24
  const low=1-Math.exp(-2*Math.PI*320/ctx.sampleRate)
  const high=1-Math.exp(-2*Math.PI*2700/ctx.sampleRate)
  let heel=0,sole=0
  return sample(ctx,.36,(t,noise)=>{
    heel+=low*(noise-heel)
    sole+=high*(noise-sole)
    // The short contact transient is followed by softer sole friction.
    const hit=Math.exp(-decay*t)*(1-Math.exp(-730*t))
    const roll=Math.max(0,t-.043)
    const rub=roll*37*Math.exp(-roll*29)
    const pitch=heavy?73:98
    const thump=Math.sin(2*Math.PI*(pitch*t+.95*(1-Math.exp(-55*t))))
    return hit*(1.1*heel+.24*thump)+(.16*hit+.33*rub)*(sole-heel)
  })
}

function rolling(ctx){
  let low=0,hiss=0
  const a=1-Math.exp(-2*Math.PI*175/ctx.sampleRate)
  const b=1-Math.exp(-2*Math.PI*1150/ctx.sampleRate)
  return sample(ctx,2,(t,noise)=>{
    low+=a*(noise-low)
    hiss+=b*(noise-hiss)
    // Whole periods at the loop boundary. Fade the random component at
    // the seam to avoid a repeating click in the rolling sound.
    const engine=Math.sin(2*Math.PI*67*t)+.47*Math.sin(2*Math.PI*134*t)
    const edge=Math.min(1,t*65,(2-t)*65)
    return .13*engine+edge*(low+.36*(hiss-low))
  })
}

export function streetAudio(button){
  if(!button)return {enabled:false,update(){},stop(){}}
  const Context=globalThis.AudioContext||globalThis.webkitAudioContext
  let ctx,master,step,landing,passing,engine,lastDistance,airborne,phase,elapsed
  const feet=new Set()
  button.disabled=!Context
  const pressed=on=>button.setAttribute('aria-pressed',String(on))
  pressed(false)

  function quietFeet(){
    for(const source of feet){source.disconnect();source.stop()}
    feet.clear()
  }
  function stop(){
    pressed(false)
    if(!ctx)return
    document.removeEventListener('visibilitychange',visibility)
    window.removeEventListener('pagehide',stop)
    master?.disconnect()
    quietFeet()
    passing?.source.stop()
    const old=ctx
    ctx=master=step=landing=passing=engine=null
    if(old.state!=='closed')old.close().catch(()=>{})
  }
  function visibility(){if(document.hidden)stop()}

  button.onclick=async()=>{
    if(ctx)return stop()
    if(!Context||document.hidden)return
    let pending
    try{
      pending=ctx=new Context()
      document.addEventListener('visibilitychange',visibility)
      window.addEventListener('pagehide',stop)
      if(ctx.state!=='running')await ctx.resume()
      // A second click or a backgrounded page may have closed this context.
      if(!pending||pending!==ctx)return
      if(document.hidden||ctx.state!=='running')return stop()
      step=pavement(ctx,false)
      landing=pavement(ctx,true)
      master=ctx.createGain()
      master.gain.value=.16
      master.connect(ctx.destination)
      lastDistance=undefined
      airborne=false
      phase=0
      elapsed=.1
      pressed(true)
    }catch{
      if(!pending||pending===ctx){
        stop()
        button.disabled=true
        button.title='이 환경에서는 소리를 재생할 수 없습니다.'
      }
    }
  }

  function foot(land,speed){
    const source=ctx.createBufferSource(),level=ctx.createGain()
    source.buffer=land?landing:step
    source.playbackRate.value=.94+.12*Math.random()
    level.gain.value=land ? .83 : .34+.08*Math.min(5,speed)
    source.connect(level)
    level.connect(master)
    feet.add(source)
    source.onended=()=>{feet.delete(source);source.disconnect();level.disconnect()}
    source.start()
  }

  function busSound(state,buses){
    let strength=0,balance=0,rate=1
    for(const bus of buses){
      if(!(bus.speed>.1))continue
      // Walking uses east/north/up. Vehicle poses use Three's east/up/south.
      const dx=bus.x-state.x,dz=bus.z+state.y,dy=bus.y-state.z
      const d=Math.hypot(dx,dz,dy)
      if(!(d<48))continue
      const amount=(1-d/48)**2*Math.min(1,bus.speed/8)*(bus.fade??1)
      if(amount<=strength)continue
      strength=amount
      balance=.86*(dx*Math.cos(state.heading)+dz*Math.sin(state.heading))/Math.max(d,2)
      rate=.82+Math.min(18,bus.speed)*.032
    }
    // One shared looping voice, driven by the most audible moving bus.
    if(!passing){
      if(!strength)return
      const source=ctx.createBufferSource(),level=ctx.createGain(),pan=ctx.createStereoPanner?.()
      source.buffer=engine??=rolling(ctx)
      source.loop=true
      level.gain.value=0
      source.connect(level)
      if(pan){level.connect(pan);pan.connect(master)}
      else level.connect(master)
      source.start()
      source.onended=()=>{source.disconnect();level.disconnect();pan?.disconnect()}
      passing={source,level,pan}
    }
    const now=ctx.currentTime
    passing.level.gain.setTargetAtTime(strength*.47,now,.072)
    if(!strength){
      passing.source.stop(now+.42)
      passing=null
      return
    }
    passing.source.playbackRate.setTargetAtTime(rate,now,.14)
    passing.pan?.pan.setTargetAtTime(balance,now,.088)
  }

  function update(state,dt,buses=[]){
    if(!master)return
    if(document.hidden)return stop()
    const {speed,grounded,distance}=state
    const delta=distance-lastDistance
    lastDistance=distance
    if(!Number.isFinite(delta)||delta<0||delta>1){
      phase=0
      airborne=!grounded
    }else if(!grounded){
      if(!airborne)quietFeet()
      airborne=true
      phase=0
    }else if(airborne){
      airborne=false
      foot(true,speed)
    }else if(delta>0){
      // Match the stride in actor.js, but use actual travel to remain silent
      // against walls and when the smoothed visual speed is decaying.
      phase+=delta/(.64+.35*Math.max(0,Math.min(1,(speed-2)/2.6)))
      if(phase>=1){phase%=1;foot(false,speed)}
    }
    elapsed+=dt
    if(elapsed>=.066){
      elapsed=0
      busSound(state,typeof buses==='function'?buses():buses)
    }
  }
  return {update,stop,get enabled(){return !!master}}
}
