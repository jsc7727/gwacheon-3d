import * as T from 'three'

// Web overview only. Positions are ENU metres in the existing city frame.
const views=new WeakMap()
// These windows isolate complete GLB paint components in overview_streets.py.
// Do not clip the road surface, adjacent dashes, or J27's yellow crossings.
const holds={
  Cross:[[231,-57,241,-50],[266,-77,273,-68],[340,-97,349,-88]],
  Frame:[[260,-81,265,-71],[274,-75,279,-64]]
}
const omit=kind=>(holds[kind]||[]).map(([l,b,r,t])=>
  `if(p.x>${l}. && p.y>${b}. && p.x<${r}. && p.y<${t}.) discard;`
).join('\n')
const shared=`
  uniform sampler2D streetEdges;
  float streetHash(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973));
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
  }
  float streetNoise(vec2 p){
    vec2 i=floor(p),v=fract(p);
    v=v*v*(3.-2.*v);
    return mix(mix(streetHash(i),streetHash(i+vec2(1.,0.)),v.x),
               mix(streetHash(i+vec2(0.,1.)),streetHash(i+1.),v.x),v.y)-.5;
  }
`
const asphalt=`
  // Interior distances fade to zero off mapped carriageways. A slim band of
  // darker aggregate at the shoulder blends into gently bleached asphalt.
  float edgeM=8.*zone.r;
  float edge=smoothstep(.0,.42,edgeM)*(1.-smoothstep(.54,2.35,edgeM));
  float exposed=smoothstep(1.4,6.8,edgeM);
  float wear=streetNoise(p*.33)*(.18+.1*exposed);
  float chips=streetNoise(p*4.1)*nearDetail;
  vec3 road=mix(diffuseColor.rgb,vec3(.061,.079,.096),.34);
  road*=vec3(.87,.955,1.03)*(1.+.27*patches+.65*wear+.19*chips);
  road*=1.-.25*edge+.10*exposed-.10*zone.b;
  // Two surveyed tree axes lie inside RW 661 yet outside RDL_RDAR_AS.
  // Visually soften the disputed asphalt under the retained crowns. No
  // implied sidewalk or planted strip, no change to the trees or lanes.
  vec2 d1=p-vec2(255.5,-77.03),d2=p-vec2(248.16,-77.02);
  float crowns=max(1.-smoothstep(0.,6.54,dot(d1,d1)),1.-smoothstep(0.,4.93,dot(d2,d2)));
  diffuseColor.rgb=mix(road,vec3(.26,.253,.213),.66*crowns*(1.-smoothstep(0.,.055,zone.r)));
`
const paving=`
  // Keep the original 1.8 m concrete map. Block variation disappears before
  // the sub-metre pattern can alias at the scale of the entire city.
  float edgeM=zone.g*4.;
  float border=smoothstep(.0,.25,edgeM)*(1.-smoothstep(.35,1.2,edgeM));
  vec2 cell=p/vec2(.60,.30);
  vec2 w=max(fwidth(cell),vec2(.0001));
  float fine=1.-smoothstep(.15,.65,max(w.x,w.y));
  vec2 seam=abs(fract(cell+.5)-.5);
  vec2 line=1.-smoothstep(vec2(.005),vec2(.017)+.57*w,seam);
  float blockTone=.10*(streetHash(floor(cell))-.5)-.22*max(line.x,line.y);
  vec3 slab=mix(diffuseColor.rgb,vec3(.51,.464,.39),.27);
  diffuseColor.rgb=slab*(1.+.16*patches+fine*blockTone-.23*border);
`
const granite=`
  float fleck=streetNoise(p*5.2)*nearDetail;
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.52,.525,.49),.41)
                   *(1.+.12*patches+.23*fleck-.08*zone.g);
`
const paint=`
  // White and yellow paint stay on the exported stripe geometry, including
  // the separately documented approximate bars. B only changes contrast.
  float grain=streetNoise(p*3.6)*nearDetail;
  diffuseColor.rgb*=vec3(.91,.925,.94)*(1.+.062*patches+.115*grain+.056*zone.b);
`
const finishes={
  Road:asphalt,Width:asphalt,Paving:paving,Walk:paving,Curb:granite,Concrete:granite,
  Frame:paint,Stripe:paint,Dash:paint,Cross:paint,Yellow:paint
}

export function streetMaterial(obj,redraw){
  const m=obj.material
  // The same materials appear on buildings, bridges and garden parts. Require
  // the actual source node name as well as the material before cloning it.
  const name=obj.name
  const expected=name==='Roads'?'Road':name==='RoadWidths'?'Width':name==='Garden_Walk'?'Walk':
    /^(?:Road|Width)_(Paving|Curb|Concrete|Frame|Stripe|Dash|Cross|Yellow)$/.exec(name)?.[1]
  if(!expected||m?.name!==expected||obj.userData?.buildingId)return null
  let view=views.get(redraw)
  if(!view){
    const url=new URL('./overview-streets.png',import.meta.url).href
    const edges=new T.TextureLoader().load(url,()=>redraw())
    edges.colorSpace=T.NoColorSpace
    view={edges,materials:new WeakMap()}
    views.set(redraw,view)
  }
  if(view.materials.has(m))return view.materials.get(m)
  const copy=m.clone(),original=m.onBeforeCompile,key=m.customProgramCacheKey()
  const code=finishes[expected]
  copy.customProgramCacheKey=()=>key+'-overview-street-'+expected
  copy.onBeforeCompile=function(shader,renderer){
    original.call(this,shader,renderer)
    shader.uniforms.streetEdges={value:view.edges}
    shader.fragmentShader=shared+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      {
        vec3 at=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        vec2 p=vec2(at.x,-at.z);
        vec3 zone=${expected==='Walk'?'vec3(0.)':'texture2D(streetEdges,p/2048.+.5).rgb'};
        float nearDetail=1.-smoothstep(.046,.21,length(fwidth(p)));
        float patches=streetNoise(p*.072);
        ${omit(expected)}
        ${code}
      }
    `)
  }
  view.materials.set(m,copy)
  return copy
}
