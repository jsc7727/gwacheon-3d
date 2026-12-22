import * as T from 'three'
import waterways from '../../../packages/gis/waterways.json' with {type:'json'}

// Derive a stable longitudinal coordinate from the same local ENU guides
// and smoothing passes as river_plan.py. Its monotone grade runs along
// Galhyeon and against Jebiul. This is a visual flow, not measured velocity.
function segments(guide){
  let line=guide
  for(const metres of [6,3,1.5]){
    const next=[line[0]]
    for(let i=1;i<line.length;i++){
      const [x,y]=line[i-1],[a,b]=line[i],dx=a-x,dy=b-y
      const t=Math.min(.25,metres/Math.hypot(dx,dy))
      next.push([x+t*dx,y+t*dy],[a-t*dx,b-t*dy])
    }
    next.push(line.at(-1))
    line=next
  }
  let start=0
  return line.slice(1).map(([a,b],i)=>{
    const [x,y]=line[i],length=Math.hypot(a-x,b-y)
    const segment={x,y,length,u:(a-x)/length,v:(b-y)/length,start}
    start+=length
    return segment
  })
}

function streamCoordinates(source){
  const lines=[...segments(waterways.galhyeon.guide),
    ...segments(waterways.jebiul.guide.slice().reverse())]
  const p=source.attributes.position,channel=new T.BufferAttribute(new Float32Array(p.count*4),4)
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),y=-p.getZ(i)
    let nearest=Infinity
    for(const seg of lines){
      const {u,v}=seg,dx=x-seg.x,dy=y-seg.y
      const t=T.MathUtils.clamp(dx*u+dy*v,0,seg.length)
      const ax=dx-u*t,ay=dy-v*t,d2=ax*ax+ay*ay
      if(d2<nearest){
        nearest=d2
        channel.setXYZW(i,seg.start+t,u*dy-v*dx,u,v)
      }
    }
  }
  const copy=new T.BufferGeometry()
  for(const [key,a] of Object.entries(source.attributes))copy.setAttribute(key,a)
  copy.setIndex(source.index)
  copy.setAttribute('waterGuide',channel)
  return copy
}

const ripples=`
  // Small ripples affect the lit normal only. Do not move the water, raise
  // its edges, or join disconnected wet patches across the dry riverbed.
  vec2 st=vWaterGuide.xy;
  float footprint=max(length(fwidth(st)),.00001);
  float detail=1.-smoothstep(.025,.17,footprint);
  float time=gcWindClock*(1.-.52*gcSeason.w);
  float meander=sin(st.x*2.9+st.y*4.9-time*1.13);
  float a=sin(st.x*10.2+st.y*3.4-time*3.12+meander);
  float b=sin(st.x*17.6-st.y*13.7-time*4.3+1.6*a);
  float c=sin(st.x*37.3+st.y*23.1-time*6.1+b);
  vec2 axis=normalize(vWaterGuide.zw);
  vec2 slope=axis*(.079*a+.042*b)+vec2(-axis.y,axis.x)*(.089*b+.048*c*detail);
  float visible=(.3+.7*detail)*(1.-smoothstep(.21,.56,footprint));
  normal=normalize(normal+mat3(viewMatrix)*vec3(slope.x,0.,-slope.y)*visible);
  float ripple=.6*a+.4*b;
  roughnessFactor=clamp(roughnessFactor-.074*visible+.047*ripple,.09,.31);
  diffuseColor.rgb*=vec3(.82,1.02,1.09)*(1.+.19*ripple*visible);
`

const grass=`
  float bladeSeed(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.11369,.13787));
    a+=dot(a,a.yzx+19.19);
    return fract((a.x+a.y)*a.z);
  }
`
const meadow=`
  vec3 at=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
  vec2 p=at.xz;
  float footprint=length(fwidth(p));
  float closeUp=(1.-smoothstep(.011,.062,footprint))*(1.-smoothstep(8.,26.,distance(p,gcFeet)));
  if(closeUp>0.){
    // Short tapered flecks aligned to each existing turf surface. Rotate the
    // patch frame away from the district grid and soften subpixel boundaries.
    vec2 q=mat2(.80,.60,-.60,.80)*p;
    float lean=sin(.42*p.x+.26*p.y-1.64*gcWindClock);
    vec2 cell=q*vec2(95.,34.);
    cell.x+=.41*floor(cell.y);
    float tint=bladeSeed(floor(cell));
    vec2 f=fract(cell);
    float edge=abs(f.x-.5-(f.y-.5)*(.55*tint-.28+.23*lean));
    float blade=(1.-smoothstep(.025,.18+.33*(1.-f.y),edge))*sin(f.y*3.14159);
    float fleck=(blade-.29)*(tint+.55);
    float weight=closeUp*(1.-.96*gcSeason.w);
    diffuseColor.rgb*=1.+weight*(fleck*.46+.24*(tint-.5));
    diffuseColor.rgb+=weight*blade*(vec3(.018,.054,.006)+gcSeason.z*vec3(.049,-.027,.0));
    normal=normalize(normal+mat3(viewMatrix)*vec3(.14*fleck,0.,.12*(tint-.5))*weight);
  }
`

function finish(source,key,uniforms){
  const m=source.clone()
  const prior=source.onBeforeCompile,program=source.customProgramCacheKey()
  m.customProgramCacheKey=()=>program+'-walk-'+key
  m.onBeforeCompile=function(shader,gl){
    prior.call(this,shader,gl)
    Object.assign(shader.uniforms,uniforms)
    const stream=key==='stream',pond=key==='pond'
    const anchor='#include <begin_vertex>'
    if(stream||pond){
      const value=stream?'waterGuide':'vec4(position.x,-position.z,.68,.7332)'
      shader.vertexShader=(stream?'attribute vec4 waterGuide;\n':'')+'varying vec4 vWaterGuide;\n'+
        shader.vertexShader.replace(anchor,anchor+'\n vWaterGuide='+value+';')
    }
    const lighting='#include <lights_physical_fragment>'
    shader.fragmentShader='uniform float gcWindClock; uniform vec4 gcSeason; uniform vec2 gcFeet;\n'+
      (stream||pond?'varying vec4 vWaterGuide;\n':grass)+shader.fragmentShader.replace(lighting,
        '{\n'+(stream||pond?ripples:meadow)+'\n}\n'+lighting)
  }
  return m
}

export function nature(scene,objects,climate){
  const clock={value:0},feet={value:new T.Vector2()}
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches
  const uniforms={gcWindClock:clock,gcFeet:feet,
    gcSeason:climate?.uniforms?.seasons??{value:new T.Vector4(0,1,0,0)}}
  const patches=[],cache=new WeakMap()
  let active=false,shown=false
  for(const name of ['Water','GardenParts_Water','Garden_Lawn','GardenGround_Lawn','Park','River_Lawn']){
    const obj=objects.get(name)
    if(!obj?.geometry||obj.userData?.buildingId)continue
    const key=name==='Water'?'stream':name==='GardenParts_Water'?'pond':'grass'
    if(!obj.material?.isMeshStandardMaterial)continue
    patches.push({obj,key,stream:key==='stream'?streamCoordinates(obj.geometry):null})
  }
  function show(on){
    if(shown===on)return
    shown=on
    for(const item of patches){
      const {obj,key,stream}=item
      if(on){
        item.old=obj.material
        item.mesh=obj.geometry
        let variants=cache.get(item.old)
        if(!variants){variants=new Map();cache.set(item.old,variants)}
        if(!variants.has(key))variants.set(key,finish(item.old,key,uniforms))
        obj.material=variants.get(key)
        if(stream)obj.geometry=stream
      }else{
        obj.material=item.old
        obj.geometry=item.mesh
      }
    }
  }
  return {
    start(){active=true},
    update(dt,x,y,ultra){
      if(!active)return
      show(ultra)
      if(!ultra)return
      feet.value.set(x,-y)
      if(!reduced&&Number.isFinite(dt))clock.value+=T.MathUtils.clamp(dt,0,.1)
    },
    stop(){show(false);active=false}
  }
}
