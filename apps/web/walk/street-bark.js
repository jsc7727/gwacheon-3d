import * as T from 'three'

// Reconstruct the ring parameterisation of tree_asset.py's transported
// branch frames. Keep continuous cos/sin coordinates across every seam.
// Leaf quads already have different widths, lengths and bends in Blender.
export function stemGeometry(source){
  const {position,color}=source.attributes,idx=source.index?.array
  if(!idx||!color||idx.length!==66000)return source
  const data=new T.BufferAttribute(new Float32Array(position.count*4),4)
  const a=new T.Vector3(),b=new T.Vector3()
  let next=-1,length=0,phase=0,leaves=0,rings=0
  for(let i=0;i<idx.length;){
    const v=idx[i],hue=color.getX(v)/color.getY(v)
    // Brown petioles are single triangles, without enough area for grain.
    if(hue>=1&&hue<1.4){i+=3;continue}
    if(idx[i+3]!==v||idx[i+4]!==idx[i+2])return source
    if(hue<1){
      const seed=(++leaves*.61803398875)%1
      data.setXYZW(v,0,0,seed,-1)
      data.setXYZW(idx[i+1],-1,.43,seed,-1)
      data.setXYZW(idx[i+2],0,1,seed,-1)
      data.setXYZW(idx[i+5],1,.43,seed,-1)
      i+=6
      continue
    }
    let n=1
    while(n<=16&&idx[i+6*n-5]!==v)n++
    if(![3,5,7,16].includes(n))return source
    if(v!==next){length=0;phase=(v*.754877666%1)*6.2831853}
    a.set(0,0,0)
    b.set(0,0,0)
    for(let j=0;j<n;j++){
      const k=i+6*j
      if(idx[k+1]!==idx[i+6*((j+1)%n)]||idx[k+2]!==idx[i+6*((j+1)%n)+5])return source
      const lo=idx[k],hi=idx[k+5]
      a.x+=position.getX(lo);a.y+=position.getY(lo);a.z+=position.getZ(lo)
      b.x+=position.getX(hi);b.y+=position.getY(hi);b.z+=position.getZ(hi)
    }
    const span=a.distanceTo(b)/n
    for(let j=0;j<n;j++){
      const k=i+6*j,angle=phase+j*2*Math.PI/n
      const u=Math.cos(angle),w=Math.sin(angle)
      data.setXYZW(idx[k],u,w,length,n)
      data.setXYZW(idx[k+5],u,w,length+span,n)
    }
    next=idx[i+5]
    length+=span
    i+=6*n
    rings++
  }
  if(rings!==330||leaves!==9000)return source
  const copy=new T.BufferGeometry()
  for(const [name,attribute] of Object.entries(source.attributes))copy.setAttribute(name,attribute)
  copy.setIndex(source.index)
  copy.setAttribute('stemFrame',data)
  return copy
}

// Work in the original branch frame, not world Y. A lateral profile drifts
// slowly along the stem; smaller fissures disappear at sub-pixel scale.
const relief=`
  float gcBarkHeight=0.;
  vec2 gcRing=gcStem.xy;
  float gcFootprint=length(fwidth(gcRing));
  vec3 gcDx=dFdx(-vViewPosition),gcDy=dFdy(-vViewPosition);
  if(gcStem.w>4.){
    float trunk=step(12.,gcStem.w);
    vec2 ring=normalize(gcRing);
    float h=gcStem.z;
    float detail=1.-smoothstep(.07,.32,gcFootprint);
    vec2 stripe=ring*mix(1.95,3.8,trunk)+vec2(.47,.85)*h+gcTreeSeed*21.;
    float drift=gcLeafNoise(stripe*.72+vec2(h*.55,-h*.66));
    vec2 ridge=stripe+vec2(.65,-.69)*(drift-.5);
    float grain=gcLeafNoise(ridge);
    float flakes=gcLeafNoise(ridge*2.84+vec2(-2.,4.)*h);
    float cuts=1.-smoothstep(.017,.145+gcFootprint,abs(grain+.12*flakes-.56));
    float pore=gcLeafNoise(ridge*5.7+vec2(h*4.,-h*8.));
    float age=trunk*(1.-smoothstep(.08,.83,h+.23*drift));
    float tint=.98+.44*(drift-.5)+.23*(grain-.5);
    tint+=detail*(.47*(flakes-.5)+.28*(pore-.5)-.46*cuts);
    vec3 bark=mix(vec3(.72,.69,.68),vec3(1.21,1.24,1.32),smoothstep(.25,.83,drift));
    diffuseColor.rgb*=bark*max(.26,tint)*mix(vec3(1.),vec3(.42,.49,.39),age);
    roughnessFactor=.94;
    gcBarkHeight=(.002+.0025*trunk)*detail*(.7*flakes+.16*pore-.74*cuts);
  }
  // Surface-gradient bump affects lighting only, never depth or shadows.
  vec3 gcS=cross(gcDy,normal),gcT=cross(normal,gcDx);
  float gcDet=dot(gcDx,gcS);
  vec3 gcGrad=(gcS*dFdx(gcBarkHeight)+gcT*dFdy(gcBarkHeight))
              *sign(gcDet)/max(abs(gcDet),1.e-10);
  normal=normalize(normal-gcGrad*min(1.,.54/max(.001,length(gcGrad))));
  if(gcStem.w<-.5){
    float vein=(1.-smoothstep(.015,.09,abs(gcStem.x)))*(1.-smoothstep(.06,.35,gcFootprint));
    float fleck=gcStem.z-.5;
    diffuseColor.rgb*=vec3(1.+.29*fleck,1.+.15*fleck,1.-.11*fleck)*(.88+.18*gcStem.y+.23*vein);
    roughnessFactor=.66+.15*gcStem.z;
  }
`
const translucency=`
  #if NUM_DIR_LIGHTS > 0
    if(gcStem.w<-.5){
      vec3 lightDir=directionalLights[0].direction;
      float back=max(0.,dot(-normal,lightDir));
      float rim=pow(max(0.,dot(normalize(vViewPosition),-lightDir)),3.);
      float thin=(1.-.76*gcLeafSeasons.w)*(.075+.10*rim)*back;
      reflectedLight.indirectDiffuse+=diffuseColor.rgb*directionalLights[0].color*thin;
    }
  #endif
`

// Install only on a private, season-aware copy of the near tree material.
export function streetBark(source,wind={value:-1}){
  const material=source.clone()
  const key=source.customProgramCacheKey(),prior=source.onBeforeCompile
  material.customProgramCacheKey=()=>key+'-ring-bark'
  material.onBeforeCompile=function(shader,renderer){
    prior.call(this,shader,renderer)
    shader.uniforms.gcBreezeTime=wind
    const varying='varying vec4 gcStem; varying float gcTreeSeed;\n'
    shader.vertexShader=varying+'attribute vec4 stemFrame; uniform float gcBreezeTime; uniform vec4 gcLeafSeasons;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      gcStem=stemFrame;
      gcTreeSeed=0.;
      #ifdef USE_INSTANCING
        gcTreeSeed=fract(dot(instanceMatrix[3].xz,vec2(.0387,.0679)));
        // One continuous bend for touching wood and leaf vertices. The
        // 16-sided trunk ends at 3.954 m and never exceeds a 0.291 m radius.
        // Both it and the cached shadow silhouette stay at rest.
        if(gcBreezeTime>=0. && stemFrame.w<15.){
          float branch=smoothstep(.30,2.85,length(position.xz)+max(0.,position.y-4.)*.65);
          vec3 grove=(instanceMatrix*vec4(position,1.)).xyz;
          float gust=sin(dot(grove.xz,vec2(.45,.26))-gcBreezeTime*1.64);
          float pulse=sin(gcBreezeTime*2.43+dot(grove,vec3(.52,.47,-.31)));
          float bend=(.049*gust+.021*pulse)*branch;
          if(stemFrame.w<-.5){
            // The leaf root has y=0 in stemFrame. Keep the petiole joint
            // fixed while varying the tip phase across a single branch.
            float tip=sin(gcBreezeTime*5.77+6.283185*stemFrame.z+grove.x);
            bend+=.012*tip*stemFrame.y;
          }
          vec3 flow=vec3(.84,.17*pulse,.54);
          // Inverse-rotate the common world breeze through each instance.
          transformed+=(flow*mat3(instanceMatrix))*(bend*(1.-.59*gcLeafSeasons.w)/max(.1,length(instanceMatrix[0].xyz)));
        }
      #endif
    `)
    const detail='#include <normal_fragment_maps>',light='#include <lights_fragment_end>'
    shader.fragmentShader=varying+shader.fragmentShader
      .replace(detail,detail+'\n'+relief)
      .replace(light,light+'\n'+translucency)
  }
  return material
}
