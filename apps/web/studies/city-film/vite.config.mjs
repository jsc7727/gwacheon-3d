// Local camera controls for filming the actual map. This configuration is
// only loaded by the dedicated capture server, never the public build.
import base from '../../vite.config.js'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
const file=p=>fileURLToPath(new URL(p,import.meta.url))
const recording={
  name:'gc-film',apply:'serve',enforce:'pre',
  transform(code,id){
    if(id===file('../../overview.js')){
      // Supersample the 3840×2160 aerial sequence at 1.5×. Keep the
      // interactive map's offscreen buffer budget unchanged.
      return code.replace('const budget=compact?1_700_000:6_400_000','const budget=5760*3240')
    }
    if(id===file('../../main.js')){
      return code.replace('new T.WebGLRenderer({antialias:true})','new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})')
        .replace('function draw(){','function draw(){if(window.filmLocked)return;')+
        '\n'+readFileSync(file('director.js'),'utf8')
    }
    if(id===file('../../overview-motion.js')){
      return code.replace('return {present,previewZoom,','return {setClock(t){time=t},present,previewZoom,')
    }
    if(id===file('../../walk/index.js')){
      return code.replaceAll('frame=requestAnimationFrame(loop)','')
        .replace('    if(immersive){\n      const delta=previous?', '    if(false){\n      const delta=previous?')
        .replace('    if(immersive&&scene.fog?.isFog){',`
    const m=view.projectionMatrix.elements
    for(let i=0;i<16;i+=4){m[i]+=filmX*m[i+3];m[i+1]+=filmY*m[i+3]}
    view.projectionMatrixInverse.copy(view.projectionMatrix).invert()
    if(immersive&&scene.fog?.isFog){`)
        .replace('  return {start,stop,locate,finish,origin}',`
  let filmX=0,filmY=0,filmClock=10000
  function still({t=1,x=.38,y=.19,tilt=.075,step=1/24,pan=0}={}){
    progress=t
    immersive=true
    state.tilt=tilt
    state.heading=(custom?.[2]??0)*Math.PI/180+pan
    cam.aspect=innerWidth/innerHeight
    cam.updateProjectionMatrix()
    filmX=x;filmY=y
    loop(filmClock+=step*1000)
    return [state.x,state.y,state.z,progress]
  }
  function change(place,season,hour,weather){
    surroundings.stop()
    finishes.stop()
    lighting.stop()
    climate.state.season=season
    climate.chooseWeather(weather)
    climate.preview(hour)
    lighting.start(true)
    finishes.start()
    surroundings.start()
    setQuality(true)
    if(place){
      custom=place
      put('J27')
      immersive=true
      rig.reset()
    }
  }
  return {start,stop,locate,finish,origin,still,change}`)
    }
  }
}
export default {...base,plugins:[recording,...base.plugins],server:{hmr:false,host:'127.0.0.1',port:5177,strictPort:true}}
