import * as T from 'three'

// Only the map's retained plan surfaces. GardenParts also contains the
// vertical returns on those surfaces. Never change the shared walk material.
const variants=new WeakMap()
let atlas
function contacts(redraw){
  if(!atlas){
    const url=new URL('./overview-gardens.png',import.meta.url).href
    atlas=new T.TextureLoader().load(url,()=>redraw())
    atlas.colorSpace=T.NoColorSpace
  }
  return atlas
}

const common=`
  uniform sampler2D courtyardContacts;
  float courtyardHash(vec2 p){
    vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
  }
  float courtyardVariation(vec2 p){
    vec2 f=fract(p),i=floor(p);
    f=f*f*(3.-2.*f);
    return mix(mix(courtyardHash(i),courtyardHash(i+vec2(1,0)),f.x),
               mix(courtyardHash(i+vec2(0,1)),courtyardHash(i+1.),f.x),f.y)-.5;
  }
  // By the time a course covers less than two pixels the joint is averaged out.
  float courtyardJoint(vec2 q){
    vec2 w=max(fwidth(q),vec2(.0001));
    vec2 edge=abs(fract(q+.5)-.5);
    vec2 joint=(1.-smoothstep(vec2(.004),.017+.65*w,edge))*(1.-smoothstep(.035,.48,w));
    return max(joint.x,joint.y);
  }
`
const grass=`
  float planted=weights.b;
  vec3 blade=mix(vec3(.22,.356,.112),vec3(.068,.161,.065),planted);
  float clumps=courtyardVariation(metre*.86);
  float tips=nearby*courtyardVariation(metre*4.3);
  diffuseColor.rgb=mix(diffuseColor.rgb,blade,.45+.29*planted)
    *vec3(.78,.95,.93)*(1.+.49*broad+.30*clumps+.37*tips);
`
const stone=`
  vec2 joint=metre/vec2(.96,.48);
  float cut=courtyardJoint(joint);
  float slab=(courtyardHash(floor(joint))-.5)*nearby;
  diffuseColor.rgb*=vec3(1.04,1.015,.97)*(1.+.12*broad+.10*slab-.33*cut);
`
const play=`
  // Keep the original coloured medallions and the separate dry play areas.
  float granules=courtyardVariation(metre*7.)*nearby;
  diffuseColor.rgb*=vec3(.89,.95,.91)*(1.+.15*broad+.21*granules);
`
const timber=`
  float grain=courtyardVariation(metre*vec2(.73,9.));
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.29,.155,.072),.48)
    *(1.+.18*broad+.36*nearby*grain-.27*courtyardJoint(metre/vec2(2.1,.17)));
`
const gravel=`
  float grit=courtyardVariation(metre*3.1);
  diffuseColor.rgb*=vec3(.86,.96,.93)*(1.+.19*broad+.34*nearby*grit-.17*weights.g);
`
const water=`
  // Only the six water triangles at Green Plaza. The rest of the bed stays dry.
  float glint=sin(metre.x*3.6+metre.y*6.1+4.*broad)*sin(metre.y*9.8-metre.x*1.3);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.024,.155,.158),.57)
    *(1.+.38*nearby*glint+.16*broad-.28*weights.g);
`
const finishes={
  Lawn:grass,Park:grass,Plaza:stone,Walk:stone,Paving:stone,
  Stone:stone,Curb:stone,Concrete:stone,Green:play,Aqua:play,
  Sand:gravel,Riprap:gravel,Riverbed:gravel,Water:water
}

export function gardenMaterial(obj,redraw){
  const layer=obj.userData.layer
  if(layer!=='GardenGround'&&layer!=='GardenParts')return null
  const m=obj.material
  // Clay on the ground is a drawn deck. In the parts layer it may be a
  // playhouse roof or flowers, and cannot receive the same timber finish.
  const code=m.name==='Clay'&&layer==='GardenGround'?timber:finishes[m.name]
  if(!code)return null
  if(variants.has(m))return variants.get(m)
  const copy=m.clone()
  const key=m.customProgramCacheKey(),previous=m.onBeforeCompile
  if(m.name==='Water')copy.roughness=.26
  copy.customProgramCacheKey=()=>key+'-courtyard-'+m.name
  copy.onBeforeCompile=function(shader,renderer){
    previous.call(this,shader,renderer)
    shader.uniforms.courtyardContacts={value:contacts(redraw)}
    shader.fragmentShader=common+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      {
        vec3 world=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        vec2 metre=vec2(world.x,-world.z);
        vec2 textureUV=(metre-vec2(128.,-320.))/vec2(432.,528.);
        vec3 weights=texture2D(courtyardContacts,textureUV).rgb;
        float nearby=1.-smoothstep(.045,.40,length(fwidth(metre)));
        float broad=courtyardVariation(metre*.136);
        ${code}
        diffuseColor.rgb*=1.-.48*weights.r-.20*weights.g;
      }
    `)
  }
  variants.set(m,copy)
  return copy
}
