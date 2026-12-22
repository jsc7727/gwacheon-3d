import * as T from 'three'
import {streetPaving,addRoadWear,contactMap} from './street-paving.js'
import {lighting as mapLight} from '../climate.js'

// main.js owns the single model and may mount it after walking has started.
// Update LOD with the player's camera, never with a reflection probe. Only
// the coarse, permanent members cast shadows. Small parts can stream in and
// out without triggering repeated cube captures or shadow renders.
export function walkBridge(scene,getBridge){
  let previous=null
  return camera=>{
    if(!camera){previous=null;return false}
    const bridge=getBridge?.()
    const group=bridge?.group
    const mounted=group?.parent===scene
    const shown=mounted&&group.visible?group:null
    // A mounted group that just became hidden can release its detail meshes.
    if(shown||(mounted&&previous===group))bridge.update(camera)
    if(shown===previous)return false
    previous=shown
    return true
  }
}

// Prepare once from the same street map used for lighting. This only creates
// the canvas and uploads an optional texture; no scene or light state changes.
export function prepareGroundShade(map,renderer){
  const shade=groundShade(map)
  renderer?.initTexture?.(shade)
  return shade
}

// The first cube has no previous reflection to keep visible. Follow the
// CubeCamera orientation and mipmap protocol but draw one face per frame.
// Restore the caller's exact render target even if shader compilation fails.
function captureFace(renderer,scene,camera,index){
  if(camera.coordinateSystem!==renderer.coordinateSystem){
    camera.coordinateSystem=renderer.coordinateSystem
    camera.updateCoordinateSystem()
  }
  camera.updateMatrixWorld(true)
  const target=renderer.getRenderTarget(),face=renderer.getActiveCubeFace()
  const level=renderer.getActiveMipmapLevel(),xr=renderer.xr.enabled
  const texture=camera.renderTarget.texture,mipmaps=texture.mipmapsAutoUpdate
  try{
    renderer.xr.enabled=false
    texture.mipmapsAutoUpdate=index===5&&mipmaps
    renderer.setRenderTarget(camera.renderTarget,index,camera.activeMipmapLevel)
    if(!renderer.autoClear&&renderer.state.buffers.depth.getReversed())renderer.clearDepth()
    renderer.render(scene,camera.children[index])
    if(index===5)texture.needsPMREMUpdate=true
  }finally{
    texture.mipmapsAutoUpdate=mipmaps
    renderer.xr.enabled=xr
    renderer.setRenderTarget(target,face,level)
  }
}

// A ground-level probe shows the street across the road in the windows.
// Bind no probe while capturing it, otherwise the glass would sample the
// render target it is writing. Surface tint, roughness and grain stay shared.
export function daylight(scene,renderer,objects,map,getBridge,climate,preparedShade){
  const bridgeChanged=walkBridge(scene,getBridge)
  const local={value:null}, occlusion={value:preparedShade??null}, active={value:0}
  const size=matchMedia('(pointer: coarse)').matches?256:512
  const probe=new T.WebGLCubeRenderTarget(size,{
    type:renderer.extensions.has('EXT_color_buffer_float')?T.HalfFloatType:T.UnsignedByteType,
    generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter
  })
  const camera=new T.CubeCamera(.35,1050,probe)
  const direction=new T.Vector3(-970,1420,760)
  const sky=makeSky(direction)
  sky.visible=false
  scene.add(sky)
  const sun=scene.children.find(o=>o.isDirectionalLight)
  const fill=scene.children.find(o=>o.isHemisphereLight)
  let entry
  const materials=new Set([...objects.values()].map(o=>o.material))
  const contacts=map.paving&&map.walls&&map.poles?contactMap(map):null
  let lastX=Infinity,lastY=Infinity,readyAt=null,ultra=true
  let nextFace=0,settling=false,capturedBreeze=0
  function invalidate(){
    lastX=Infinity
    readyAt=null
    nextFace=0
  }
  const surfaces=new Set(['Ground','Walk','Road','Width','Paving','Lawn','Plaza','Park','Curb','Cross','Dash','Stripe'])
  for(const m of materials){
    const glass=/^(Pane\d|Pearl|Wave|Smoked|Blind|Teal)$/.test(m.name)
    if(!glass && !surfaces.has(m.name))continue
    const previous=m.onBeforeCompile
    const key=m.customProgramCacheKey()
    const asphalt=m.name==='Road'||m.name==='Width'
    m.customProgramCacheKey=()=>key+(glass?'-city-glass':'-city-ground-'+m.name)
    m.onBeforeCompile=function(shader,gl){
      previous.call(this,shader,gl)
      if(!glass)streetPaving(shader,m,active,contacts)
      shader.uniforms.ultra=active
      shader.uniforms.localStreet=local
      shader.uniforms.nearWalls=occlusion
      shader.fragmentShader='uniform float ultra;uniform samplerCube localStreet;uniform sampler2D nearWalls;\n'+
        shader.fragmentShader
      const code=glass?`
        if (ultra > 0.5) {
          vec3 eye=normalize(vViewPosition);
          vec3 ray=inverseTransformDirection(reflect(-eye,normal),viewMatrix);
          vec3 p=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
          // Very slight variation across the pane, independent of the camera.
          vec2 st=vec2((abs(ray.x)>abs(ray.z))?p.z:p.x,p.y);
          ray.y+=.002*sin(st.x*5.1+st.y*.68);
          // Reuse one local sample. Dirty edges diffuse more of the image
          // across the street than the polished centre of the same pane.
          float glossBlur=.31+2.85*roughnessFactor*roughnessFactor;
          vec3 street=textureLod(localStreet,ray,glossBlur).rgb;
          float grazing=1.0-clamp(dot(eye,normal),0.0,1.0);
          float tint=.29+.57*grazing*grazing;
          #ifdef GC_WALK_ROOMS
            tint*=1.-.34*gcShopClarity;
          #endif
          outgoingLight=mix(outgoingLight,street*vec3(.81,.91,1.),tint);
        }
      `:`
        if(ultra > 0.5){
          vec3 p=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
          vec2 uv=(vec2(p.x,-p.z)-vec2(${map.bounds[0].toFixed(1)},${map.bounds[1].toFixed(1)}))
                     /vec2(${(map.bounds[2]-map.bounds[0]).toFixed(1)},${(map.bounds[3]-map.bounds[1]).toFixed(1)});
          vec3 shade=texture2D(nearWalls,uv).rgb;
          outgoingLight*=1.-.39*shade.r-.32*shade.g${asphalt?'-.235*shade.b':''};
        }
      `
      shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',code+'\n#include <opaque_fragment>')
    }
    m.needsUpdate=true
  }
  function enable(on){
    if(!entry)return
    ultra=on
    invalidate()
    settling=false
    renderer.toneMapping=on?T.NeutralToneMapping:entry.tone
    renderer.toneMappingExposure=on?.98+.14*entry.night:entry.exposure
    if(!on){active.value=0;local.value=null}
    if(on&&!occlusion.value)occlusion.value=prepareGroundShade(map)
  }
  function start(on){
    if(entry)stop()
    // The overview clock pauses while walking. Freeze the sky, direct light
    // and reflection colours together on entry, including fractional hours.
    const light=climate?mapLight(climate.state.hour):null
    const night=light?.night??0,twilight=light?.twilight??0
    const snow=climate?.uniforms.seasons.value.w??0
    const lerp=T.MathUtils.lerp
    entry={
      tone:renderer.toneMapping,exposure:renderer.toneMappingExposure,
      background:scene.background,fog:scene.fog,
      environment:scene.environment,reflection:scene.environmentIntensity,
      sun:sun&&{colour:sun.color.clone(),power:sun.intensity,
        position:sun.position.clone(),target:sun.target.position.clone()},
      fill:fill&&{colour:fill.color.clone(),ground:fill.groundColor.clone(),power:fill.intensity},
      night,twilight,snow
    }
    const u=sky.material.uniforms
    u.horizon.value.setRGB(.78,.86,.94).lerp(new T.Color(0xe8eff9),snow*.42)
      .lerp(new T.Color(climate?.state.hour<12?0xf7cdac:0xffad76),twilight)
      .lerp(new T.Color(0x35496b),night)
    u.zenith.value.setRGB(.085,.30,.65).lerp(new T.Color(0x92b5cc),snow*.52)
      .lerp(new T.Color(0x56659d),twilight).lerp(new T.Color(0x0a1533),night)
    u.vapour.value.setRGB(1,.998,.99).lerp(new T.Color(0xffbba1),twilight)
      .lerp(new T.Color(0x2c385a),night)
    u.glow.value.setRGB(1,.93,.78).lerp(new T.Color(0xff7739),twilight)
      .multiplyScalar((1.-night)**2)
    if(light){
      direction.copy(light.direction)
      if(sun){
        sun.color.copy(light.sun)
        sun.position.copy(sun.target.position).add(direction)
        sun.intensity=lerp(entry.sun.power-.25*twilight,.37,night)*(1.-snow*.13)
        renderer.shadowMap.needsUpdate=true
      }
      if(fill){
        fill.color.lerp(new T.Color(0xffc5a1),twilight*.65).lerp(new T.Color(0x91b6fb),night)
        fill.groundColor.lerp(new T.Color(0xe99968),twilight*.5).lerp(new T.Color(0x6077a4),night)
        fill.intensity=lerp(entry.fill.power*(1.-twilight*.21),.36,night)
      }
    }
    entry.reflectScale=lerp(1.-twilight*.41,.072,night)
    scene.environmentIntensity=entry.reflection*entry.reflectScale
    if(scene.fog)scene.fog=scene.fog.clone()
    sky.visible=true
    scene.background=null
    active.value=0
    enable(on)
  }
  function stop(){
    if(!entry)return
    bridgeChanged(null)
    sky.visible=false
    enable(false)
    scene.background=entry.background
    scene.fog=entry.fog
    if(scene.environment===entry.environment)scene.environmentIntensity=entry.reflection
    if(sun){
      sun.color.copy(entry.sun.colour)
      sun.intensity=entry.sun.power
      sun.position.copy(entry.sun.position)
      sun.target.position.copy(entry.sun.target)
      renderer.shadowMap.needsUpdate=true
    }
    if(fill){
      fill.color.copy(entry.fill.colour)
      fill.groundColor.copy(entry.fill.ground)
      fill.intensity=entry.fill.power
    }
    entry=null
  }
  const drift=!matchMedia('(prefers-reduced-motion: reduce)').matches
  function update(cam,x,y,elevation,now,dt=0,flying=false){
    if(!entry)return
    // Quality changes replace the fog object. A delayed HDR load can replace
    // the environment during a direct walk link. Neither requires a new clock.
    if(scene.fog&&entry.walkFog!==scene.fog){
      entry.walkFog=scene.fog
      scene.fog.color.lerp(sky.material.uniforms.horizon.value,
        Math.min(1,entry.twilight+entry.night+.35*entry.snow))
    }
    if(entry.environment!==scene.environment){
      entry.environment=scene.environment
      entry.reflection=scene.environmentIntensity
      scene.environmentIntensity=entry.reflection*entry.reflectScale
      invalidate()
    }
    if(bridgeChanged(cam)){
      renderer.shadowMap.needsUpdate=true
      invalidate()
    }
    sky.position.copy(cam.position)
    if(drift)sky.material.uniforms.breeze.value+=Math.min(dt,.1)
    if(!ultra)return
    if(flying){
      settling=true
      // An interrupted first capture must never mix two sets of faces.
      if(nextFace)invalidate()
      return
    }
    if(settling){readyAt=now;settling=false}
    contacts?.update(x,y)
    if(Math.hypot(x-lastX,y-lastY)<34)return
    // Direct links still give the new view its first frame. A fly-in has
    // already drawn that view, so start on the first settled update.
    if(readyAt===null)readyAt=now+180
    if(now<readyAt)return
    const partial=!local.value&&renderer.isWebGLRenderer
    if(nextFace&&Math.hypot(x-camera.position.x,y+camera.position.z)>=34)nextFace=0
    const breeze=sky.material.uniforms.breeze
    if(!nextFace){
      camera.position.set(x,elevation+3.4,-y)
      capturedBreeze=breeze.value
    }
    const currentBreeze=breeze.value
    breeze.value=capturedBreeze
    active.value=0
    local.value=null
    sky.position.copy(camera.position)
    // The reflection probe draws six faces at 256 or 512 px. Keep the
    // structure and transparent tunnel panels, but skip streamed hardware
    // in these secondary views only. Restore it before the player's draw.
    const bridge=getBridge?.()?.group
    const fine=bridge?.visible&&bridge.parent===scene
      ?bridge.children.filter(part=>part.visible&&part.userData.detail):[]
    for(const part of fine)part.visible=false
    try{
      if(partial)captureFace(renderer,scene,camera,nextFace)
      else camera.update(renderer,scene)
    }finally{
      for(const part of fine)part.visible=true
      sky.position.copy(cam.position)
      breeze.value=currentBreeze
    }
    if(partial&&++nextFace<6)return
    nextFace=0
    local.value=probe.texture
    active.value=1
    lastX=camera.position.x;lastY=-camera.position.z
  }
  return {start,stop,enable,update,direction,active,local}
}

function groundShade(map){
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=2048
  const ctx=canvas.getContext('2d')
  const [w,s,e,n]=map.bounds
  ctx.fillStyle='#000'
  ctx.fillRect(0,0,2048,2048)
  ctx.scale(2048/(e-w),2048/(n-s))
  ctx.translate(-w,-s)
  ctx.fillStyle='#f00'
  ctx.beginPath()
  for(const ring of map.walls.slice(0,-1)){
    ctx.moveTo(ring[0],ring[1])
    for(let i=2;i<ring.length;i+=2)ctx.lineTo(ring[i],ring[i+1])
    ctx.closePath()
  }
  ctx.filter='blur(4px)'
  ctx.fill('evenodd')
  ctx.filter='blur(1.3px)'
  ctx.globalAlpha=.6
  ctx.fill('evenodd')
  // Use the same coordinates as the collision map for tree and lamp bases.
  // Isolate road edges in green to avoid darkening the complete carriageway.
  ctx.globalAlpha=.88
  ctx.beginPath()
  for(const [x,y,radius] of map.poles){
    const r=radius===.19?1.6:.76
    ctx.moveTo(x+r,y)
    ctx.arc(x,y,r,0,Math.PI*2)
  }
  ctx.fill()
  ctx.globalCompositeOperation='lighter'
  ctx.filter='blur(.68px)'
  ctx.strokeStyle='#0f0'
  ctx.lineWidth=.89
  ctx.beginPath()
  for(const line of map.streets){
    ctx.moveTo(line[0],line[1])
    for(let i=2;i<line.length;i+=2)ctx.lineTo(line[i],line[i+1])
    ctx.closePath()
  }
  ctx.stroke()
  addRoadWear(ctx)
  const result=new T.CanvasTexture(canvas)
  result.flipY=false
  return result
}

function makeSky(direction){
  const sky=new T.Mesh(new T.SphereGeometry(920,48,32),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,
    uniforms:{
      breeze:{value:0},lightDirection:{value:direction},horizon:{value:new T.Color()},zenith:{value:new T.Color()},
      vapour:{value:new T.Color()},glow:{value:new T.Color()}
    },
    vertexShader:`varying vec3 vDir;
    void main(){vDir=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`
    varying vec3 vDir;
    uniform float breeze;
    uniform vec3 lightDirection,horizon,zenith,vapour,glow;
    float rand(vec2 p){
      vec3 u=fract(p.xyx*vec3(.1031,.1030,.0973));
      u+=dot(u,u.yzx+33.33);
      return fract((u.x+u.y)*u.z);
    }
    float cloud(vec2 p){
      vec2 q=floor(p),r=fract(p);
      r=r*r*(3.-2.*r);
      return mix(mix(rand(q),rand(q+vec2(1.,0.)),r.x),mix(rand(q+vec2(0.,1.)),rand(q+1.),r.x),r.y);
    }
    void main(){
      vec3 d=normalize(vDir);
      float alt=max(d.y,0.);
      vec3 c=mix(horizon,zenith,pow(alt,.59));
      float sun=max(dot(d,normalize(lightDirection)),0.);
      vec2 p=d.xz*vec2(2.8,4.1)/(.19+alt);
      p+=vec2(-.014,.004)*breeze;
      float f=cloud(p)*.55+cloud(p*2.3)*.28+cloud(p*5.5)*.13+cloud(p*13.)*.06;
      float clouds=smoothstep(.57,.79,f)*smoothstep(.025,.29,alt);
      c=mix(c,vapour,clouds*.85);
      c+=glow*(.27*pow(sun,17.)+1.6*pow(sun,800.)+3.*pow(sun,5000.));
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
  }))
  sky.frustumCulled=false
  sky.renderOrder=-10
  return sky
}
