import paths from '../overview-car-paths.json' with {type:'json'}
import {CanvasTexture,Vector2} from 'three'

// The coarse contact map covers 1.7 km. Keep a second, 48 m view for
// the last few centimetres at street level. Both use ENU metres. The
// 6 m snap is exactly 64 texels, so moving the mask never moves its grain.
const span=48,texels=512,snap=6
function tracks(ctx,inside){
  for(const {points,bus} of paths.paths){
    for(const side of [-1,1]){
      let pen=false
      for(let i=0;i<points.length;i++){
        const a=points[Math.max(i-1,0)],p=points[i],b=points[Math.min(i+1,points.length-1)]
        if(inside&&!inside(p[0],p[1])&&!inside(a[0],a[1])&&!inside(b[0],b[1])){
          pen=false
          continue
        }
        const dx=b[0]-a[0],dy=b[1]-a[1]
        const offset=side*(bus?.89:.74)/Math.max(.001,Math.hypot(dx,dy))
        const x=p[0]+dy*offset,y=p[1]-dx*offset
        if(pen)ctx.lineTo(x,y)
        else ctx.moveTo(x,y)
        pen=true
      }
    }
  }
}

// Reuse the blue channel of the existing ENU contact mask. Only soften
// the tone on actual asphalt meshes along the two simulated wheel sweeps.
// These are not additional lanes or observations of the state of the road.
export function addRoadWear(ctx){
  ctx.globalCompositeOperation='lighter'
  ctx.strokeStyle='#0000ff'
  ctx.lineWidth=.59
  ctx.lineJoin='round'
  ctx.lineCap='round'
  ctx.globalAlpha=.72
  ctx.filter='blur(.39px)'
  ctx.beginPath()
  tracks(ctx)
  ctx.stroke()
}

// No inferred curb lines, wheel ruts, or edits to the footfall mesh.
// The local mask is shared by all physical street materials. Its channels
// are wall/post contact, the registered sidewalk edge, and wheel polish.
export function contactMap(map){
  const texture={value:null},origin={value:new Vector2(-1e6,-1e6)}
  let ctx
  const walls=map.walls.slice(0,-1)
  function update(x,y){
    const centre=origin.value
    if(Math.abs(x-centre.x)<snap&&Math.abs(y-centre.y)<snap)return false
    if(!ctx){
      const canvas=document.createElement('canvas')
      canvas.width=canvas.height=texels
      ctx=canvas.getContext('2d',{alpha:false})
      if(!ctx)return false
      texture.value=new CanvasTexture(canvas)
      texture.value.flipY=false
      ctx.lineJoin=ctx.lineCap='round'
    }
    centre.set(Math.round(x/snap)*snap,Math.round(y/snap)*snap)
    const left=centre.x-span/2,bottom=centre.y-span/2,ratio=texels/span
    ctx.setTransform(ratio,0,0,ratio,-left*ratio,-bottom*ratio)
    ctx.globalCompositeOperation='source-over'
    ctx.globalAlpha=1
    ctx.fillStyle='#000'
    ctx.fillRect(left,bottom,span,span)
    ctx.globalCompositeOperation='lighter'
    function inside(u,v){
      return Math.abs(u-centre.x)<span/2+3&&Math.abs(v-centre.y)<span/2+3
    }
    function outlines(rings){
      ctx.beginPath()
      for(const ring of rings){
        let pen=false
        for(let j=2;j<ring.length;j+=2){
          const a=ring[j-2],b=ring[j-1],c=ring[j],d=ring[j+1]
          if(Math.max(a,c)<left-2||Math.min(a,c)>left+span+2||
             Math.max(b,d)<bottom-2||Math.min(b,d)>bottom+span+2){
            pen=false
            continue
          }
          if(!pen)ctx.moveTo(a,b)
          ctx.lineTo(c,d)
          pen=true
        }
      }
    }
    function band(width,strength){
      ctx.lineWidth=width
      ctx.globalAlpha=strength
      ctx.stroke()
    }
    outlines(walls)
    for(const [u,v,r] of map.poles){
      if(!inside(u,v))continue
      ctx.moveTo(u+r,v)
      ctx.arc(u,v,r,0,Math.PI*2)
    }
    ctx.strokeStyle='#f00'
    band(1.18,.11);band(.67,.16);band(.36,.27);band(.15,.44)
    outlines(map.paving)
    ctx.strokeStyle='#0f0'
    band(.85,.11);band(.48,.24);band(.22,.51)
    ctx.beginPath()
    tracks(ctx,inside)
    ctx.strokeStyle='#00f'
    band(.81,.14);band(.52,.20);band(.34,.23);band(.21,.21)
    texture.value.needsUpdate=true
    return true
  }
  return {texture,origin,update}
}

const grain=`
  uniform float walkPaving;
  float pavementHash(vec2 p){
    vec3 t=fract(p.xyx*vec3(.1031,.11369,.13787));
    t+=dot(t,t.yzx+19.19);
    return fract((t.x+t.y)*t.z)-.5;
  }
  float pavementNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(pavementHash(i),pavementHash(i+vec2(1,0)),f.x),
               mix(pavementHash(i+vec2(0,1)),pavementHash(i+1.),f.x),f.y);
  }
`

// The 1.8 m concrete_pavement repeat has three 600 mm blocks across,
// six 300 mm courses down, half a block shifted on even rows. Use the
// original UV, including the GLB V flip, to reinforce those same seams.
const paving=`
  #ifdef USE_MAP
    vec2 course=vMapUv*vec2(3.,6.);
    vec2 extent=vec2(.60,.30);
    vec2 px=max(vec2(.00015),fwidth(course)*extent);
    course.x+=.5*(1.-mod(floor(course.y),2.));
    vec2 fromCentre=(fract(course)-.5)*extent;
    vec2 corner=abs(fromCentre)-(.5*extent-.008);
    vec2 rim=max(corner,vec2(0.));
    float r=length(rim);
    float inside=.008-r-min(max(corner.x,corner.y),0.);
    vec2 outward=(r>.00001?rim/r:(corner.x>corner.y?vec2(1,0):vec2(0,1)))*sign(fromCentre);
    float sampleM=max(.00015,dot(abs(outward),px));
    float fine=1.-smoothstep(.04,.16,max(px.x,px.y));
    float seam=(1.-smoothstep(.0015,.005+.5*sampleM,inside))*min(1.,.008/sampleM)*fine;
    float lip=smoothstep(.002,.005,inside)*(1.-smoothstep(.005,.011,inside))
              *(1.-smoothstep(.002,.028,sampleM));
    float slab=pavementHash(floor(course));
    float warmth=pavementHash(floor(course)+19.);
    float fleck=pavementNoise(metres*71.)*(1.-smoothstep(.004,.017,footprintM));
    float face=1.+.16*fine*slab+.13*age+.27*fleck-.51*seam+.034*lip;
    diffuseColor.rgb*=mix(vec3(1.),face*(1.+fine*warmth*vec3(.082,.02,-.048)),up);
    roughnessFactor=clamp(roughnessFactor+up*(.14*seam-.042*lip+.046*slab*fine),.15,1.);
    #ifdef USE_NORMALMAP_TANGENTSPACE
      normal=normalize(normal+(tbn*vec3(outward,0.))*(.235*lip*up));
    #endif
  #endif
`

const asphalt=`
  // Aggregate is in world metres. Remove frequencies once unresolved to
  // prevent sparkling during camera motion and the overview handoff.
  float chips=pavementNoise(metres*24.)*(1.-smoothstep(.012,.051,footprintM));
  float grit=pavementNoise(metres*97.)*(1.-smoothstep(.003,.013,footprintM));
  float wear=.19*pavementNoise(metres*3.4)+.25*age;
  // Polishing follows the recorded vehicle paths on the asphalt itself.
  // Break up each band with the underlying aggregate. Never paint a new
  // centreline or place a decal over a crossing or traffic arrow.
  float polish=contact.b*clamp(.81+.6*wear+.36*chips,.32,1.);
  float gritBed=contact.g*clamp(.65+.88*age+.4*chips,.12,1.);
  diffuseColor.rgb*=1.+up*(wear+.29*chips+.66*grit-.26*polish);
  diffuseColor.rgb+=vec3(.041,.031,.021)*gritBed*up;
  roughnessFactor=clamp(roughnessFactor+up*(.075*chips+.14*grit-.15*wear-.27*polish+.11*gritBed),.35,1.);
  normal=normalize(mix(normal,nonPerturbedNormal,.27*polish*up));
`
const stone=`
  float grit=pavementNoise(metres*62.)*(1.-smoothstep(.004,.022,footprintM));
  diffuseColor.rgb*=1.+up*(.13*age+.30*grit);
`
const paint=`
  float grains=pavementNoise(metres*38.)*(1.-smoothstep(.008,.036,footprintM));
  float scuff=contact.b*smoothstep(-.14,.3,grains+.56*age);
  diffuseColor.rgb*=1.+up*(.091*age+.17*grains-.036-.23*scuff);
  roughnessFactor=clamp(roughnessFactor-.14*scuff*up,.29,1.);
`

// Called after the shared PBR hook and before the seasonal snow layer.
// No sampler, geometry or material is replaced. The active uniform is also
// zero during cubemap captures, standard quality and the return to the map.
export function streetPaving(shader,material,active,local){
  const name=material.name
  const finish=/^(?:Ground|Walk|Paving|Plaza)$/.test(name)?paving:
    /^(?:Road|Width)$/.test(name)?asphalt:name==='Curb'?stone:
      /^(?:Dash|Cross|Stripe)$/.test(name)?paint:null
  if(!finish||shader.uniforms.walkPaving)return
  shader.uniforms.walkPaving=active
  if(local){
    shader.uniforms.gcFootContact=local.texture
    shader.uniforms.gcFootCentre=local.origin
    shader.fragmentShader='uniform sampler2D gcFootContact; uniform vec2 gcFootCentre;\n'+shader.fragmentShader
  }
  const anchor='#include <clearcoat_normal_fragment_begin>'
  shader.fragmentShader=grain+shader.fragmentShader.replace(anchor,`
    if(walkPaving>.5){
      vec3 worldP=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
      vec2 metres=vec2(worldP.x,-worldP.z);
      float footprintM=length(fwidth(metres));
      float age=pavementNoise(metres*.46)+.46*pavementNoise(metres*2.7);
      float up=smoothstep(.68,.94,dot(nonPerturbedNormal,viewMatrix[1].xyz))
                *(1.-smoothstep(.17,.74,footprintM));
      vec3 contact=vec3(0.);
      ${local?`
        // Leave a texel margin for filtering with a 6 m resnap and the
        // longest 4.55 m third-person camera arm in the same direction.
        float nearGround=1.-smoothstep(8.,12.5,length(vViewPosition));
        if(nearGround>0. && up>0.){
          vec2 at=(metres-gcFootCentre)/${span.toFixed(1)}+.5;
          float lod=max(0.,log2(max(.001,footprintM*${(texels/span).toFixed(4)})));
          contact=textureLod(gcFootContact,at,lod).rgb*nearGround;
        }
      `:''}
      ${finish}
      diffuseColor.rgb*=1.-up*(.49*contact.r+.29*contact.g)*(1.+.19*age);
    }
    ${anchor}
  `)
}
