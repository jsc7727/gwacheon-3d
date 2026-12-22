// 3D overview copies only. The packed RoofStudy and Plant names come from
// the reviewed assemblies. Do not infer a tank from a fan, a lattice or any
// generic Equipment box. See packages/gis/v42-building-detail.md.
const panels=/^(RoofStudy|Plant|Aerial)_Solar$/
const machinery=/^(RoofStudy|Plant)_(Alu|Steel|Zinc|Shade|PearlWhite|Concrete)$|^Aerial_Steel$/
const installed=new WeakSet()

const surface=`
  {
    // dFdx in view space tracks the screen footprint even on orthographic
    // maps. Use the shorter axis to keep detail on oblique elevations.
    float footprint=min(length(dFdx(vViewPosition)),length(dFdy(vViewPosition)));
    float resolved=1.-smoothstep(.12,.69,footprint);
    vec3 n=normalize(nonPerturbedNormal);
    vec3 up=viewMatrix[1].xyz;
    float top=dot(n,up);
    float light=.5+.5*dot(n,viewMatrix[0].xyz*.76+viewMatrix[2].xyz*.65);
    float face=smoothstep(.05,.97,top);
    float winter=gcRoofSeasons.w;
    float day=1.-gcRoofNight;
`

const housings=`
    if(resolved>0.){
      // Retain the actual slats and individual polygon normals. A warm glint
      // on upper lips and a cool occlusion tint on downward returns separate
      // the lips, dark fan wells and concrete upstands when zooming in.
      vec3 p=(vec4(-vViewPosition,0.)*viewMatrix).xyz+cameraPosition;
      float weather=sin(p.x*2.67+p.z*1.49)*sin(p.z*1.42-p.x*.75+p.y*3.64);
      float edge=1.-smoothstep(.015,.11,footprint);
      float turn=.79+.17*light+.14*face-.22*smoothstep(.05,.9,-top);
      float brush=sin(p.y*61.+.36*p.x)*edge*(1.-face);
      float glaze=face*day*(.04+.07*winter);
      vec3 response=vec3(turn+.04*weather+.047*brush)+vec3(glaze,.85*glaze,.033);
      diffuseColor.rgb*=mix(vec3(1.),response,resolved);
      roughnessFactor=clamp(roughnessFactor+resolved*(.05*weather+.04*brush-.074*face),.14,1.);
    }
  }
`
const photovoltaic=`
    vec2 width=max(fwidth(vPanel.xy),vec2(.001));
    if(resolved>0.&&vPanel.z>.8){
      // Edge polish only at the four exported corners. Leave the original
      // conductive grid and any physical divider between half panels.
      vec2 uv=vPanel.xy;
      vec2 inset=min(uv,1.-uv);
      vec2 rim=(1.-smoothstep(vec2(.008),.016+width,inset))*min(vec2(1.),.027/width);
      float border=max(rim.x,rim.y);
      float fresnel=pow(1.-clamp(n.z,0.,1.),3.);
      float sky=day*face*(.05+.17*fresnel+.04*winter);
      diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.85,.96,1.08)+
        vec3(.16,.35,.62)*sky+vec3(.26,.31,.33)*border,resolved);
      roughnessFactor=mix(roughnessFactor,.16+.07*vPanel.w+.21*border,resolved);
    }
  }
`

export function roofDetail(obj,base,env){
  const solar=panels.test(obj.name)
  if(!(solar?base:machinery.test(obj.name))||!obj.userData?.ranges||!obj.material?.isMeshStandardMaterial)return base
  const source=base||obj.material,copy=base||source.clone()
  if(installed.has(copy))return copy
  installed.add(copy)
  const before=source.onBeforeCompile,key=source.customProgramCacheKey()
  copy.customProgramCacheKey=()=>key+'-roof-detail-'+(solar?'pv':'case')
  copy.onBeforeCompile=function(shader,renderer){
    before.call(this,shader,renderer)
    shader.uniforms.gcRoofNight=env.night
    shader.uniforms.gcRoofSeasons=env.seasons
    const anchor='#include <clearcoat_normal_fragment_begin>'
    shader.fragmentShader='uniform float gcRoofNight; uniform vec4 gcRoofSeasons;\n'+
      shader.fragmentShader.replace(anchor,surface+(solar?photovoltaic:housings)+anchor)
  }
  return copy
}
