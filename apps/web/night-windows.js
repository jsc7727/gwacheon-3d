import {DataTexture,RGFormat,Vector4,MathUtils} from 'three'

// Some non-window objects (signs, solar arrays, guardrails and roof lights)
// share the same glass materials. Select the exported facade batches first.
export function isWindow(obj){
  return /^(Facade|Glazing|Entry)$/.test(obj?.userData?.layer)
    && /^(Pane[0-3]|Pearl|Teal|Smoked|Wave)$/.test(obj.material?.name)
    && !!obj.userData.ranges
}

// Illustration only. There is no live occupancy or real lighting schedule.
// Use integer seeds from GIS buildings and panel positions, never the clock.
function sample(key){
  key=Math.imul(key^(key>>>16),0x7feb352d)
  key=Math.imul(key^(key>>>15),0x846ca68b)
  return ((key^(key>>>16))>>>0)/4294967296
}

const width=1024
function windowData(obj,buildings){
  const {index,attributes:{position:p,normal:n}}=obj.geometry
  if(!index||!n||!p)return null
  // Two bytes per vertex, no modifications to the GLB or extra draw calls.
  // R = 0 untouched, 1 reflective, 2..255 brightness.
  // G = temperature (4 bits), simulated occupancy class (2), corner (2).
  const rows=Math.ceil(p.count/width)
  const data=new Uint8Array(width*rows*2)
  const refs=new Uint8Array(p.count)
  for(let i=0;i<index.count;i++)refs[index.getX(i)]++
  const smoked=obj.material.name==='Smoked'
  let found=false
  for(const [key,[first,count]] of Object.entries(obj.userData.ranges)){
    const b=buildings[key]
    if(!b?.height||!Number.isFinite(b.groundM))continue
    const seed=Number(key.slice(2))
    const grade=b.groundM-55
    const floors=b.floors||Math.max(0,...(b.units||[]).map(u=>u.floors||0))
    const home=/^0[12]/.test(b.bdType),school=/^08/.test(b.bdType)
    const office=!home&&!school&&b.height>=18
    // Height per storey groups neighbours. Only actual glass boundaries
    // determine where light begins or ends, including on stepped podiums.
    const pitch=floors?b.height/floors:home?3:4
    const span=(office?9:home?4.6:6.6)*(1+.45*sample(seed+5))
    const occupancy=(home ? .53 : school ? .12 : office ? .36 : .42)+.24*(sample(seed)-.5)
    for(let i=first;i+5<first+count;i+=3){
      const a=index.getX(i)
      // Isolated rectangular quads in the packed city. Leave shared edges,
      // curved glass, narrow spandrels and multi-storey sheets unchanged.
      if(index.getX(i+1)!==a+1||index.getX(i+2)!==a+2||index.getX(i+3)!==a||
         index.getX(i+4)!==a+2||index.getX(i+5)!==a+3)continue
      i+=3
      if(refs[a]!==2||refs[a+1]!==1||refs[a+2]!==2||refs[a+3]!==1||Math.abs(n.getY(a))>.12)continue
      const low=p.getY(a),high=p.getY(a+2),h=Math.abs(high-low)
      if(h<1.12||h>6.3||Math.abs(p.getY(a+1)-low)>.25||Math.abs(p.getY(a+3)-high)>.25)continue
      const dx=p.getX(a+1)-p.getX(a),dz=p.getZ(a+1)-p.getZ(a)
      const w2=dx*dx+dz*dz
      if(w2<.25||w2>64)continue
      const half=(low+high)*.5-grade
      if(half<-.4||half>b.height+.5)continue
      const x=(p.getX(a)+p.getX(a+2))*.5,z=(p.getZ(a)+p.getZ(a+2))*.5
      const nx=n.getX(a),nz=n.getZ(a)
      const side=seed*131+Math.round(nx*13)*31+Math.round(nz*13)
      const storey=side*127+Math.floor(half/pitch)
      const bay=Math.floor((x*nz-z*nx)/span+sample(side))
      const room=Math.imul(storey,49157)+bay
      const lobby=Math.min(low,high)-grade<.75&&h>2.05
      const density=lobby ? .83 : occupancy+(office ? .45 : .15)*(sample(storey)-.5)
      const lit=sample(room)<density
      // Keep contiguous panes of a room on the same switch.
      const power=(.31+.64*sample(room+913))*(smoked ? .56 : 1)*(lobby ? 1.09 : 1)
      const cool=office&&!lobby&&sample(storey+47)<.52
      const tint=(cool ? .70 : lobby ? .13 : office ? .31 : .02)+sample(room-148)*.26
      const r=lit?1+Math.min(254,Math.round(power*254)):1
      const use=school?3:lobby?2:home?0:office?1:2
      const g=Math.round(tint*15)*16+use*4
      const flip=low>high?2:0
      for(let j=0;j<4;j++){
        const offset=(a+j)*2
        data[offset]=r
        data[offset+1]=g+((j<2?j:5-j)^flip)
      }
      found=true
    }
  }
  if(!found)return null
  const texture=new DataTexture(data,width,rows,RGFormat)
  texture.needsUpdate=true
  return texture
}

// Illustrative evening occupancy, in local hours. Each threshold is the
// fraction of potential rooms still lit. Shared by overview and street
// cameras, independent of frame rate and continuous through midnight.
const schedules=new WeakMap()
function schedule(uniforms){
  if(schedules.has(uniforms))return schedules.get(uniforms)
  const out=new Vector4()
  let previous
  const result={get value(){
    const hour=uniforms.hour?.value??19
    if(previous!==hour){
      previous=hour
      const t=hour<12?hour+24:hour
      const quiet=(start,end,wake,remain)=>1-(1-remain)*MathUtils.smoothstep(t,start,end)*
        (1-MathUtils.smoothstep(t,wake,33))
      out.set(quiet(20.8,25.9,28.4,.135), // homes
              quiet(18.4,23.7,29.7,.077), // offices
              quiet(20.5,24.4,29.2,.115), // low shops and lobbies
              quiet(17.0,21.3,29.6,.068)) // education
    }
    return out
  }}
  schedules.set(uniforms,result)
  return result
}

const vertex=`
  vec2 paneCode=floor(texelFetch(paneTable,ivec2(gl_VertexID%1024,gl_VertexID/1024),0).rg*255.+.5);
  vec2 corners=mod(vec2(paneCode.y,floor(paneCode.y*.5)),2.);
  float tint=floor(paneCode.y/16.);
  int occupancy=int(mod(floor(paneCode.y*.25),4.));
  float threshold=.025+.95*fract(paneCode.x*.618034+tint*.414214);
  float lit=smoothstep(threshold-.025,threshold+.025,paneSchedule[occupancy]);
  float strength=paneCode.x==0.?-1.:lit*(paneCode.x-1.)/254.;
  vPaneLight=vec4(corners,strength,tint/15.);
`
const lighting=`
  {
    // Crossfade at dusk so the setting sun cannot dim windows briefly
    // between the maximum twilight value and the onset of night.
    float dusk=mix(.38*paneTwilight,1.,paneNight);
    vec2 fw=fwidth(vPaneLight.xy);
    if(dusk>0. && vPaneLight.z>=0.){
      vec2 uv=vPaneLight.xy;
      float strength=vPaneLight.z;
      float tone=vPaneLight.w;
      float detail=1.-smoothstep(.18,.75,max(fw.x,fw.y));
      // As a window shrinks, replace its sill and jamb gradients by their
      // mean instead of letting single sampled pixels flash during rotation.
      float sides=smoothstep(0.,.105,min(uv.x,1.-uv.x));
      float inside=(.59+.41*smoothstep(.04,.88,uv.y))*(.53+.47*sides);
      float falloff=mix(.76,inside,detail);
      #ifdef GC_WALK_ROOMS
        falloff*=gcRoomTransmission;
      #endif
      vec3 white=mix(vec3(1.,.56,.31),vec3(1.,.89,.69),smoothstep(.0,.53,tone));
      white=mix(white,vec3(.62,.82,1.),smoothstep(.49,.96,tone));
      float turnOn=smoothstep(.30-.22*strength,.85-.30*strength,dusk);
      float grazing=1.-abs(dot(normal,geometryViewDir));
      float spec=grazing*grazing;
      vec3 reflection=vec3(.007,.021,.049)*(.35+.6*spec+.29*tone);
      outgoingLight=mix(outgoingLight,outgoingLight*.63+reflection,dusk);
      outgoingLight+=white*strength*turnOn*falloff*(1.-.46*spec);
    }
  }
`

const installed=new WeakSet()
export function nightWindows(material,climate,obj,buildings){
  if(installed.has(material))return material
  const table=obj&&buildings&&isWindow(obj)?windowData(obj,buildings):null
  // No verified rectangle -> keep the original shader.
  if(!table)return material
  installed.add(material)
  const uniforms=climate.uniforms??climate
  const before=material.onBeforeCompile,key=material.customProgramCacheKey()
  material.customProgramCacheKey=()=>key+'-district-windows'
  material.onBeforeCompile=function(shader,renderer){
    before.call(this,shader,renderer)
    shader.uniforms.paneNight=uniforms.night
    shader.uniforms.paneTwilight=uniforms.twilight
    shader.uniforms.paneSchedule=schedule(uniforms)
    shader.uniforms.paneTable={value:table}
    shader.vertexShader='uniform highp sampler2D paneTable; uniform vec4 paneSchedule; varying vec4 vPaneLight;\n'+
      shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+vertex)
    shader.fragmentShader='uniform float paneNight,paneTwilight; varying vec4 vPaneLight;\n'+
      shader.fragmentShader.replace('#include <opaque_fragment>',lighting+'\n#include <opaque_fragment>')
  }
  material.addEventListener('dispose',()=>table.dispose())
  material.needsUpdate=true
  return material
}
