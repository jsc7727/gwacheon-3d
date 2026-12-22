import {DataTexture,FloatType,LinearFilter,LinearMipmapLinearFilter,RedFormat,RGBAFormat} from 'three'

// Work only on current GLB roof batches. The draw ranges retain individual
// building IDs even though a single mesh covers many unrelated buildings.
const decks=['Roof_Roof0','Roof_Roof1','Roof_Roof2','Roof_Paving','Roof_Walk']
const fittings=['RoofStudy_Roof0','RoofStudy_Concrete','RoofStudy_Frame','RoofStudy_Earth',
  'RoofStudy_Solar','Aerial_Solar','Plant_Solar','Plant_Frame','Plant_Concrete','Plant_Alu','Plant_Steel']
const panels=['RoofStudy_Solar','Aerial_Solar','Plant_Solar']
const maps=new WeakMap()

// One channel per roof plan. Leave an 8-texel margin so filtered lookups
// never sample an adjacent roof. Geometry and the original UVs stay intact.
const size=128
function stamp(data,width,tile,xy,a,b,c,value){
  const ax=xy.x(a),ay=xy.y(a),bx=xy.x(b),by=xy.y(b),cx=xy.x(c),cy=xy.y(c)
  const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx)-.5))
  const x1=Math.min(size-1,Math.floor(Math.max(ax,bx,cx)-.5))
  const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy)-.5))
  const y1=Math.min(size-1,Math.floor(Math.max(ay,by,cy)-.5))
  const area=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
  if(Math.abs(area)<.00001)return
  for(let y=y0;y<=y1;y++){
    const row=(tile.y+y)*width+tile.x
    for(let x=x0;x<=x1;x++){
      const u=((x+.5-ax)*(cy-ay)-(y+.5-ay)*(cx-ax))/area
      const v=((y+.5-ay)*(bx-ax)-(x+.5-ax)*(by-ay))/area
      if(u>=0&&v>=0&&u+v<=1)data[row+x]=value
    }
  }
}

function roofAtlas(objects){
  const evidence=new Set(['RoofStudy_Concrete','Plant_Solar','Plant_Concrete']
    .flatMap(name=>Object.keys(objects.get(name)?.userData.ranges||{})))
  const plans=[],lookup=new Map()
  for(const name of decks){
    const obj=objects.get(name)
    if(!obj)continue
    const {index,attributes:{position:p,normal}}=obj.geometry
    const coords=new Float32Array(Math.ceil(p.count/256)*256*4)
    for(const [key,[first,length]] of Object.entries(obj.userData.ranges)){
      if(!evidence.has(key))continue
      const levels=new Map()
      for(let i=first;i<first+length;i+=3){
        const a=index.getX(i),b=index.getX(i+1),c=index.getX(i+2)
        if(normal.getY(a)<.9999)continue
        const y=p.getY(a)
        if(Math.max(Math.abs(p.getY(b)-y),Math.abs(p.getY(c)-y))>.01)continue
        const level=Math.round(y*100)
        if(!levels.has(level)){
          const plan={key,y,p,coords,edges:new Map(),triangles:[],minX:Infinity,maxX:-Infinity,minZ:Infinity,maxZ:-Infinity}
          levels.set(level,plan)
          plans.push(plan)
        }
        const plan=levels.get(level)
        plan.triangles.push([a,b,c])
        for(const [j,k] of [[a,b],[b,c],[c,a]]){
          const x=p.getX(j),z=p.getZ(j)
          plan.minX=Math.min(plan.minX,x);plan.maxX=Math.max(plan.maxX,x)
          plan.minZ=Math.min(plan.minZ,z);plan.maxZ=Math.max(plan.maxZ,z)
          const edge=Math.min(j,k)*p.count+Math.max(j,k)
          if(!plan.edges.delete(edge))plan.edges.set(edge,[j,k])
        }
      }
      if(levels.size)lookup.set(obj,coords)
    }
  }
  const cols=Math.max(1,Math.ceil(Math.sqrt(plans.length))), width=cols*size
  const mask=new Uint8Array(width*width)
  for(const [slot,plan] of plans.entries()){
    const {key,y,p,coords,minX,minZ,maxX,maxZ,edges,triangles}=plan
    const tile={x:slot%cols*size,y:Math.floor(slot/cols)*size}
    const scale=(size-16)/Math.max(maxX-minX,maxZ-minZ,1)
    const uv=q=>({x:i=>8+(q.getX(i)-minX)*scale,y:i=>8+(q.getZ(i)-minZ)*scale})
    const xy=uv(p)
    // Align the membrane grain with the longest exterior edge, not a
    // triangulation diagonal or an arbitrary compass direction.
    let u=1,v=0,longest=0
    for(const [i,j] of edges.values()){
      const dx=p.getX(j)-p.getX(i),dz=p.getZ(j)-p.getZ(i),len=Math.hypot(dx,dz)
      if(len>longest){u=dx/len;v=dz/len;longest=len}
    }
    for(const tri of triangles){
      stamp(mask,width,tile,xy,...tri,255)
      for(const i of tri){
        const x=p.getX(i)-minX,z=p.getZ(i)-minZ
        coords.set([x*u+z*v,z*u-x*v,(tile.x+xy.x(i))/width,(tile.y+xy.y(i))/width],i*4)
      }
    }
    // Only project existing fittings directly above this particular terrace.
    // A tower 60 m above its podium cannot put a contact stain on the podium.
    for(const name of fittings){
      const obj=objects.get(name),range=obj?.userData.ranges?.[key]
      if(!range)continue
      const {index,attributes:{position:q,normal}}=obj.geometry
      const layer=uv(q)
      for(let i=range[0];i<range[0]+range[1];i+=3){
        const j=index.getX(i),dz=q.getY(j)-y
        if(dz<.04||dz>4.5||normal.getY(j)<.8)continue
        stamp(mask,width,tile,layer,j,index.getX(i+1),index.getX(i+2),0)
      }
    }
  }
  const contact=new DataTexture(mask,width,width,RedFormat)
  contact.minFilter=LinearMipmapLinearFilter
  contact.magFilter=LinearFilter
  contact.generateMipmaps=true
  contact.needsUpdate=true
  return {contact,lookup}
}

const membrane=`
  varying vec4 vDeck;
  uniform sampler2D deckContact;
  float deckHash(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.11369,.13787));
    a+=dot(a,a.yzx+19.19);
    return fract((a.x+a.y)*a.z)-.5;
  }
  float deckWeather(vec2 p){
    vec2 i=floor(p),r=fract(p);
    r=r*r*(3.-2.*r);
    return mix(mix(deckHash(i),deckHash(i+vec2(1,0)),r.x),
               mix(deckHash(i+vec2(0,1)),deckHash(i+1.),r.x),r.y);
  }
`
const finishDeck=`
  vec2 deckUV=vDeck.xy;
  vec2 footprint=max(fwidth(deckUV),vec2(.001));
  float wear=deckWeather(deckUV*.095)*.22+deckWeather(deckUV*.45)*.095;
  vec2 cell=deckUV*deckPitch;
  vec2 seam=abs(fract(cell+.5)-.5);
  vec2 w=footprint*deckPitch;
  vec2 joint=(1.-smoothstep(vec2(0.),w,seam))*min(vec2(1.),.024/w)*(1.-smoothstep(.12,.42,w));
  float freeDeck=.65*textureLod(deckContact,vDeck.zw,1.2).r+.35*textureLod(deckContact,vDeck.zw,2.2).r;
  if(vDeck.z>0.){
    float shade=1.-freeDeck;
    diffuseColor.rgb*=vec3(.95,.985,1.)*(.94+wear-.48*shade-.29*max(joint.x,joint.y));
    roughnessFactor=clamp(roughnessFactor+.09*wear-.15*shade,.5,1.);
  }
`

// These three packed layers consist of disjoint rectangular quads. Map UVs
// to their four real corners, including the pitch of each existing panel.
// Do not infer a module on the flat, unobserved or construction-stage roofs.
const finishPanel=`
  vec2 st=vPanel.xy*panelCells;
  vec2 w=max(fwidth(st),vec2(.0001));
  vec2 bars=1.-smoothstep(vec2(0.),w,abs(fract(st+.5)-.5));
  bars*=min(vec2(1.),.042/w)*(1.-smoothstep(.20,.48,w));
  if(vPanel.z>.8){
    float conductor=max(bars.x,bars.y);
    diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.78,.89,1.02)*(.93+.13*vPanel.w),
                         vec3(.5,.59,.63),conductor*.52);
    roughnessFactor=.19+.035*vPanel.w+.12*conductor;
  }
`

export function roofMaterial(obj,objects){
  const name=obj.name,solar=panels.includes(name)
  if(!solar&&!decks.includes(name))return null
  let coords,contact
  if(solar){
    const geo=obj.geometry
    if(!geo.index||geo.index.count%6||geo.index.count!==geo.attributes.position.count*1.5)return null
    for(let i=0;i<geo.index.count;i+=6){
      const first=i/6*4
      if(geo.index.getX(i)!==first||geo.index.getX(i+1)!==first+1||geo.index.getX(i+2)!==first+2
          ||geo.index.getX(i+3)!==first||geo.index.getX(i+4)!==first+2||geo.index.getX(i+5)!==first+3)return null
    }
  }else{
    if(!objects)return null
    if(!maps.has(objects))maps.set(objects,roofAtlas(objects))
    const atlas=maps.get(objects),values=atlas.lookup.get(obj)
    if(!values)return null
    coords=new DataTexture(values,256,values.length/1024,RGBAFormat,FloatType)
    coords.needsUpdate=true
    contact=atlas.contact
  }
  const source=obj.material,copy=source.clone()
  const key=source.customProgramCacheKey()
  copy.customProgramCacheKey=()=>key+'-overview-'+name
  copy.onBeforeCompile=function(shader,gl){
    source.onBeforeCompile.call(this,shader,gl)
    const varying=solar?'varying vec4 vPanel;':'varying vec4 vDeck;uniform highp sampler2D deckCoords;'
    const setUV=solar?`
      int k=gl_VertexID%4;
      vPanel=vec4(float(k==1||k==2),float(k>=2),normal.y,fract(float(gl_VertexID/4)*.61803));
    `:`
      vDeck=texelFetch(deckCoords,ivec2(gl_VertexID%256,gl_VertexID/256),0);
    `
    shader.vertexShader=varying+'\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+setUV)
    const finish=solar?finishPanel:finishDeck
    const header=solar?'varying vec4 vPanel; const vec2 panelCells=vec2(6.,'+(name==='Plant_Solar'?'12.':'6.')+');':
      membrane+'const vec2 deckPitch='+(obj.material.name.startsWith('Roof')?'vec2(.23,.44);':'vec2(.8,1.2);')
    if(!solar){
      shader.uniforms.deckCoords={value:coords}
      shader.uniforms.deckContact={value:contact}
    }
    shader.fragmentShader=header+'\n'+shader.fragmentShader.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n'+finish)
  }
  return copy
}
