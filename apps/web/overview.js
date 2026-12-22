import {overviewSky} from './overview-sky.js'
import {sightWindow} from './citizens/sight.js'
import {roofDetail} from './building-detail/roof-detail.js'
import {createWeather} from './weather/weather.js'
import {streetFurniture} from './street-furniture.js'
import * as T from 'three'
import {seasonFoliage} from './season-foliage.js'
import {seasonGround,groundSeasonKey} from './season-ground.js'
import {nightWindows,isWindow} from './night-windows.js'
import {nightStreets,streetLightKey} from './night-streets.js'
import {lighting} from './climate.js'
import {cutaway} from './bridge-cutaway.js'
import {bridgePanels} from './bridge-panels.js'
import {createSignalLights} from './signal-lights.js'
import {createMotion} from './overview-motion.js'
import {landscape} from './overview-forest.js'
import {roofMaterial} from './overview-roofs.js'
import {gardenMaterial} from './overview-gardens.js'
import {streetMaterial} from './overview-streets.js'
import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js'
import {overviewBase} from './overview-base.js'
import landURL from './overview-land.png?url'

// North-up parcel classes, not surveyed vegetation. Translate the codes before
// filtering so that a pavement/woodland boundary cannot turn into a field.
const landTints=new Map([
  [0, [255,255,255]], [80,[231,233,230]], [160,[187,202,152]],
  [210,[154,197,142]], [255,[117,153,113]]
])
function terrainTint(redraw){
  const image=new Image()
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=1
  const ctx=canvas.getContext('2d')
  ctx.fillStyle='white'
  ctx.fillRect(0,0,1,1)
  const texture=new T.CanvasTexture(canvas)
  image.onload=()=>{
    canvas.width=image.width
    canvas.height=image.height
    ctx.drawImage(image,0,0)
    const pixels=ctx.getImageData(0,0,image.width,image.height)
    for(let i=0;i<pixels.data.length;i+=4){
      pixels.data.set(landTints.get(pixels.data[i])||landTints.get(0),i)
    }
    ctx.putImageData(pixels,0,0)
    texture.dispose()
    texture.needsUpdate=true
    redraw()
  }
  image.src=landURL
  return texture
}

// Metre-based shading stays fixed on the original vertices while orbiting.
const grain=`
  float aerialHash(vec2 v){
    vec3 t=fract(v.xyx*vec3(.1031,.11369,.13787));
    t+=dot(t,t.yzx+19.19);
    return fract((t.x+t.y)*t.z);
  }
  float aerialNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(aerialHash(i),aerialHash(i+vec2(1,0)),f.x),
               mix(aerialHash(i+vec2(0,1)),aerialHash(i+1.),f.x),f.y)-.5;
  }
`
const ground=`
  vec2 uv=vec2(at.x,-at.z)/2048.+.5;
  // Blend parcel tones at block scale. Never sample class IDs as colour.
  vec3 tint=textureLod(landTint,uv,1.55).rgb;
  float textureScale=.125*aerialNoise(at.xz*.023)+.10*aerialNoise(at.xz*.13);
  // Light relief based only on the actual surface gradient and elevation.
  vec3 slope=normalize(cross(dFdx(at),dFdy(at)));
  float bank=smoothstep(.038,.22,length(slope.xz));
  float contour=abs(fract(at.y/5.+.5)-.5);
  float width=clamp(fwidth(at.y)*.2,.012,.17);
  float line=1.-smoothstep(.0,width,contour);
  tint*=mix(vec3(.98,1.,1.03),vec3(.831,.916,.90)*(1.-.11*line),bank);
  diffuseColor.rgb*=mix(vec3(1.),tint*tint,overviewAmount);
  diffuseColor.rgb*=1.+textureScale*overviewAmount;
`
const leaves=`
  vec2 p=at.xz+at.y*vec2(.37,.23);
  float fine=1.-smoothstep(.45,1.4,length(fwidth(p)));
  float detail=.78*aerialNoise(p*.39)+.59*aerialNoise(p*1.3)+.46*aerialNoise(p*.10);
  // Break up broad faces at closer zoom without moving the canopy or trunk.
  detail+=fine*(.66*aerialNoise(p*3.2)+.31*aerialNoise(p*6.4));
  vec3 tint=mix(vec3(.041,.134,.071),vec3(.18,.295,.083),aerialNoise(p*.044)+.5);
  diffuseColor.rgb=mix(diffuseColor.rgb,tint,.64)*max(.25,1.+detail)*vec3(.71,.86,.91);
`
const lowGreen=`
  float mottling=.27*aerialNoise(at.xz*.041)+.14*aerialNoise(at.xz*.27);
  diffuseColor.rgb*=vec3(.79,.91,.88)*(1.+mottling);
`
// Keep the walker's material hooks, probes, and inspection view isolated.
function aerialMaterial(m,tint,amount){
  const code=m.name==='Ground'?ground:/^Leaf\d$/.test(m.name)?leaves:
    /^(Park|Forest|Lawn)$/.test(m.name)?lowGreen:null
  if(!code)return null
  const copy=m.clone(),key=m.customProgramCacheKey()
  const original=m.onBeforeCompile
  copy.customProgramCacheKey=()=>key+'-overview-'+m.name
  copy.onBeforeCompile=function(shader,gl){
    original.call(this,shader,gl)
    shader.uniforms.landTint={value:tint}
    shader.uniforms.overviewAmount=amount
    shader.fragmentShader=grain+'uniform sampler2D landTint; uniform float overviewAmount;\n'+
      shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 at=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        ${code}
      `)
  }
  return copy
}

// For an orthographic camera the depth buffer is already linear. Opposite
// samples cancel the slope of a plane. Only nearby concavities contribute.
const finish=`
  varying vec2 coord;
  uniform sampler2D colour,depthMap;
  uniform vec2 pixel;
  uniform float metresPerPixel,range,focus,night,twilight;
  vec3 haze(vec2 delta){
    vec3 glow=texture2D(colour,coord+delta*pixel).rgb;
    return max(glow-vec3(.19,.14,.09),vec3(0.));
  }
  vec2 centre;
  float horizon(vec2 stepUV,float dist,float z){
    float dy=(z-texture2D(depthMap,centre+stepUV).r)*range;
    float rise=dy*inversesqrt(dy*dy+dist*dist);
    return rise*(1.-smoothstep(6.,32.,abs(dy)));
  }
  float recess(vec2 direction,float radius,float z){
    float r=clamp(radius/metresPerPixel,1.5,40.);
    // Match the nearest-filtered centre texel on both sides. Half-pixel
    // rounding otherwise gives false occlusion bands on open slopes.
    vec2 offset=round(direction*r);
    vec2 v=offset*pixel;
    float d=length(offset)*metresPerPixel;
    return max(0.,horizon(v,d,z)+horizon(-v,d,z)-.065);
  }
  void main(){
    // Keep fine window mullions smooth when the backing resolution is
    // between one and two samples per output pixel.
    vec2 spread=.5*max(vec2(0.),fwidth(coord)-pixel);
    vec3 c=.25*(texture2D(colour,coord+spread).rgb+texture2D(colour,coord-spread).rgb
               +texture2D(colour,coord+vec2(spread.x,-spread.y)).rgb
               +texture2D(colour,coord+vec2(-spread.x,spread.y)).rgb);
    centre=(floor(coord/pixel)+.5)*pixel;
    float z=texture2D(depthMap,centre).r;
    if(z<.99999){
      float shade=0.;
      vec2 dir=vec2(1.,0.);
      for(int i=0;i<6;i++){
        shade+=recess(dir,2.,z)+.67*recess(dir,7.5,z);
        dir=mat2(.8660254,.5,-.5,.8660254)*dir;
      }
      c*=exp(-.114*shade);
      float farSide=smoothstep(-470.,1180.,z*range-focus);
      vec3 air=mix(vec3(.58,.705,.81),vec3(.88,.381,.185),twilight);
      c=mix(c,mix(air,vec3(.041,.077,.157),night),.072*farSide);
      if(night>.001){
        vec3 bloom=haze(vec2(3,0))+haze(vec2(-3,0))+haze(vec2(0,3))+haze(vec2(0,-3));
        bloom+=.38*(haze(vec2(5,5))+haze(vec2(-5,5))+haze(vec2(5,-5))+haze(vec2(-5,-5)));
        c+=night*.068*bloom;
      }
    }else{
      // Keep the sunset colour near the horizon and grade towards a cool sky.
      vec3 upper=mix(vec3(.25,.32,.53),vec3(.011,.022,.072),night);
      c=mix(c,upper,smoothstep(.08,1.04,coord.y)*twilight*.9);
      c*=1.+(coord.y-.5)*.58*night;
    }
    gl_FragColor=vec4(c,1.);
    #include <colorspace_fragment>
  }
`

export function overview({renderer,scene,camera,sun,sky,objects,controls,buildings,climate,city,redraw}){
  const base=overviewBase(objects.get('Ground'))
  base.visible=false
  scene.add(base)
  const env=climate.uniforms
  const weather=createWeather(env,objects)
  const furniture=streetFurniture(objects,buildings)
  furniture.group.visible=false
  scene.add(furniture.group)
  const lamps=nightStreets(objects,env)
  lamps.group.visible=false
  scene.add(lamps.group)
  const sight=sightWindow()
  const showForest=landscape(objects,scene,renderer,redraw,env,sight)
  const tint=terrainTint(redraw)
  const amount={value:1}
  // A material can occur on a roof, a wall and a kerb. All additions go
  // on map-only copies, with separate hooks for each physical surface.
  const materials=new Map(),changes=[]
  for(const obj of objects.values()){
    const m=obj.material
    const specialized=roofDetail(obj,roofMaterial(obj,objects),env)||gardenMaterial(obj,redraw)||streetMaterial(obj,redraw)
    const source=specialized||m
    const shade=groundSeasonKey(obj),light=streetLightKey(obj),pane=isWindow(obj)
    const key=[source.uuid,shade,light,pane?obj.name:''].join('/')
    if(!materials.has(key)){
      let copy=specialized||aerialMaterial(m,tint,amount)
      if(!copy&&(shade||light||pane)){
        copy=m.clone()
        copy.onBeforeCompile=m.onBeforeCompile
        const original=m.customProgramCacheKey()
        copy.customProgramCacheKey=()=>original
      }
      if(copy){
        seasonFoliage(copy,env)
        if(/^Leaf\d+$/.test(copy.name))sight.apply(copy)
        if(shade)seasonGround(obj,copy,env)
        if(pane)nightWindows(copy,env,obj,buildings)
        if(light)lamps.apply(obj,copy)
      }
      materials.set(key,copy)
    }
    if(materials.get(key))changes.push([obj,m,materials.get(key)])
  }
  // The flat motorway symbol shares a material with metal facade panels.
  // Neutralise the blue cast just on the cover so it reads apart from water.
  const cover=objects.get('Highway_Cover')
  if(cover){
    const metal=cover.material.clone()
    metal.color.set(0x858988)
    metal.roughness=.62
    changes.push([cover,cover.material,metal])
  }
  const depth=new T.DepthTexture(1,1)
  const target=new T.WebGLRenderTarget(1,1,{depthTexture:depth,colorSpace:T.SRGBColorSpace})
  const uniforms={
    night:env.night,twilight:env.twilight,colour:{value:target.texture},depthMap:{value:depth},pixel:{value:new T.Vector2()},
    metresPerPixel:{value:1},range:{value:0},focus:{value:0}
  }
  const quad=new FullScreenQuad(new T.ShaderMaterial({
    uniforms,depthTest:false,depthWrite:false,
    vertexShader:'varying vec2 coord; void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:finish
  }))
  const side=base.children[0].material
  const ink=base.children[1].material.uniforms.ink
  const shadowAt=new T.Vector3()
  const midnight=new T.Color(0x52678c),dusk=new T.Color(0xeaa07a)
  const blueSky=new T.Color(0x91b6fb),blueGround=new T.Color(0x6077a4)
  const warmSky=new T.Color(0xffc5a1),warmGround=new T.Color(0xe99968)
  const compact=matchMedia('(pointer: coarse)').matches
  const panels=bridgePanels(sight),section=cutaway()
  const signals=createSignalLights(objects)
  changes.push(...signals.changes)
  const atmosphere=overviewSky(env,compact)
  const motion=createMotion(renderer,camera,depth,compact,env,panels,signals,redraw,weather,atmosphere)
  function render(layers,bridge,showRoof,isolated){
    const extended=bridge?.visible&&bridge.userData.extended
    const only=isolated&&extended
    const visible=city.visible
    const showLand=layers.has('Park')&&layers.has('Detail')
    const {clientWidth:w,clientHeight:h}=renderer.domElement
    if(!w||!h)return
    atmosphere.update(camera,w,h,!isolated)
    // Supersample small canvases, cap the additional colour + depth buffers.
    const budget=compact?1_700_000:6_400_000
    const scale=Math.min(motion.following?1:2,Math.sqrt(budget/(w*h)),renderer.capabilities.maxTextureSize/Math.max(w,h))
    target.setSize(Math.ceil(w*scale),Math.ceil(h*scale))
    uniforms.pixel.value.set(1/target.width,1/target.height)
    uniforms.metresPerPixel.value=(camera.right-camera.left)/camera.zoom/target.width
    uniforms.range.value=camera.far-camera.near
    uniforms.focus.value=camera.position.distanceTo(controls.target)-camera.near
    amount.value=showLand?1-T.MathUtils.smoothstep(camera.zoom,3,9):0
    const bg=scene.background,sunPower=sun.intensity,fill=sky.intensity,reflection=scene.environmentIntensity
    const originalSun=sun.color.clone(),originalSky=sky.color.clone(),originalGround=sky.groundColor.clone()
    const light=lighting(climate.state.hour)
    const {night,twilight,direction}=light
    const snow=env.seasons.value.w
    env.lamps.value=layers.has('Lamps')&&layers.has('Detail')?1:0
    lamps.group.visible=!only&&!!env.lamps.value&&(night>0||twilight>0)
    // Lighting and shadows must agree for all cameras. The ordinary 2D,
    // inspection and walk cameras restore their own shadow rig on entry.
    if(!shadowAt.equals(direction)||!sun.position.equals(direction)){
      shadowAt.copy(direction)
      sun.position.copy(direction)
      renderer.shadowMap.needsUpdate=true
    }
    try{
      scene.background=light.sky
      side.color.set(0xffffff).lerp(dusk,twilight*.56).lerp(midnight,night)
      ink.value.set(0x32465a).multiplyScalar(1.-night*.97)
      sky.color.lerp(warmSky,twilight*.65).lerp(blueSky,night)
      sky.groundColor.lerp(warmGround,twilight*.5).lerp(blueGround,night)
      sun.color.copy(light.sun)
      if(!only)furniture.update(camera,layers,night)
      city.visible=!only
      base.visible=!only
      showForest(!only&&showLand,!!extended)
      panels.prepare(bridge,showRoof,climate)
      if(!showRoof)section.open(bridge,renderer)
      sight.open(motion.subject,camera,bridge)
      for(const [obj,,aerial] of changes)obj.material=aerial
      sky.intensity=T.MathUtils.lerp(.66-.14*twilight,.17,night)
      sun.intensity=T.MathUtils.lerp(3.44-.36*twilight,.29,night)*(1-snow*.13)
      scene.environmentIntensity=T.MathUtils.lerp(.38-.15*twilight,.024,night)
      weather.begin(scene,camera,sun,sky,controls.target)
      renderer.setRenderTarget(target)
      renderer.render(scene,camera)
    }finally{
      weather.end()
      renderer.setRenderTarget(null)
      furniture.group.visible=false
      city.visible=visible
      sight.close()
      section.close()
      panels.restore()
      base.visible=false
      showForest(false)
      for(const [obj,original] of changes)obj.material=original
      scene.background=bg
      sky.intensity=fill
      sun.intensity=sunPower
      scene.environmentIntensity=reflection
      sun.color.copy(originalSun)
      sky.color.copy(originalSky)
      sky.groundColor.copy(originalGround)
      lamps.group.visible=false
    }
    const mobileLayers=new Set(layers)
    if(extended)mobileLayers.add('ViaductTraffic')
    if(only)mobileLayers.add('ViaductOnly')
    motion.present(quad,mobileLayers,target.width,target.height)
  }
  return {render,motion,signals,furniture,weather,release(){furniture.group.visible=false;motion.release();target.setSize(1,1)}}
}
