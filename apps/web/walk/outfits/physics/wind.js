import {Vector3} from 'three'

// Same east/south drift as the street rain and snow. Speeds and gusts are
// artistic inputs. Integrate in simulation time so a paused coat stays still.
export function streetWind(group){
  const flow=new Vector3()
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')
  let time=0,mean=1.3,target=mean
  function setWeather(weather,seasons){
    const dry=1.3+.4*seasons.x+.8*seasons.z+.55*seasons.w
    target=dry+weather.x*1.9+weather.y*.45-weather.z*.65
  }
  function reset(){time=0;mean=target}
  function advance(dt){
    time+=dt
    if(reduced?.matches)return flow.set(0,0,0)
    mean+=(target-mean)*(1-Math.exp(-3*dt))
    const phase=time*2.3-group.position.x*.37-group.position.z*.16
    const speed=mean*(1+.26*Math.sin(phase)+.17*Math.sin(phase*2.37+.7))
    const angle=.43+.29*Math.sin(time*1.85)+group.rotation.y
    // Air pressure in the local frame, including a small upward eddy.
    const pressure=.6*speed*speed
    return flow.set(Math.cos(angle),.13*Math.sin(phase*1.91),Math.sin(angle)).multiplyScalar(pressure)
  }
  return {setWeather,reset,advance}
}
