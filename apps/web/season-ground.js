// Physical surfaces in the ENU city, never the overview plinth or traffic.
// Classify by GLB node as well as material: e.g. Frame also occurs on traffic
// paint, signs and windows. Main bodies expose top faces and vertical walls in
// a single primitive. The slope test below keeps the latter untouched.
export function groundSeasonKey(obj){
  const {name,material,userData}=obj
  const m=material?.name
  if(!m||/^(?:Leaf\d|Footprint|Solar|Water|Wave|Teal|Pane\d|Smoked|Light)$/.test(m))return null
  if(name==='Ground'&&m==='Ground')return 'terrain'
  if((name==='Roads'&&m==='Road')||(name==='RoadWidths'&&m==='Width'))return 'road'
  if(name==='Road_Paving'&&m==='Paving')return 'sidewalk'
  if(name==='GardenGround_Paving')return 'drive'
  if(/^(?:Road|Width)_(?:Curb|Concrete)$/.test(name))return 'kerb'
  if(/^(?:Garden|GardenGround|GardenParts|River|Riverside|BankGrowth|RoofStudy|Detail)_(?:Park|Lawn|Forest)$/.test(name)
    ||name==='Forest'||name==='Park')return 'grass'
  if(/^(?:Garden|GardenGround|GardenParts|CourtBase|River|Riverside)_(?:Walk|Plaza|Concrete|Curb|Stone)$/.test(name)
    ||name==='GardenGround_Clay')return 'pavement'
  if(/^GardenGround_(?:Aqua|Green|Sand)$/.test(name))return 'play'
  if(/^(?:GardenGround|River|Riverside)_(?:Riprap|Earth|Sand)$/.test(name))return 'bank'
  if(/^B_\d+$/.test(name))return userData?.height>0?'roof':null
  if(/^(?:Roof|RoofStudy)_/.test(name)||/^Detail_Roof\d$/.test(name))return 'roof'
  return null
}

const common=`
  uniform vec4 gcGroundSeasons;
  uniform float gcGroundNight, gcGroundTwilight;
  float driftHash(vec2 p){
    vec3 t=fract(p.xyx*vec3(.1031,.11369,.13787));
    t+=dot(t,t.yzx+19.19);
    return fract((t.x+t.y)*t.z);
  }
  float driftNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(driftHash(i),driftHash(i+vec2(1,0)),f.x),
               mix(driftHash(i+vec2(0,1)),driftHash(i+1.),f.x),f.y)-.5;
  }
`

// Road and sidewalk masks already come from overview-streets.js. Read the
// registered edge distance in metres. An unmapped zero never implies a bank
// of snow, and the crossing mask suppresses even the edge treatment.
const snowFraction={
  road:`smoothstep(.025,.32,8.*edge.r)*(1.-smoothstep(.42,1.26+drift,8.*edge.r))
         *(1.-smoothstep(.0,.28,edge.b))*(.085+.18*smoothstep(.18,.47,drift))`,
  sidewalk:`.25+.28*drift+.26*smoothstep(.015,.28,4.*edge.g)*(1.-smoothstep(.34,1.12,4.*edge.g))`,
  pavement:'.29+.37*drift', drive:'.12+.16*drift', play:'.32+.28*drift',
  kerb:'.70+.23*drift', roof:'.79+.45*drift', bank:'.58+.61*drift',
  grass:'.91+.37*drift', terrain:'.77+.42*drift'
}

function finish(key,hasStreetMask){
  const street=key==='road'||key==='sidewalk'
  const green=key==='grass'||key==='terrain'
  return `
    {
      float skyFacing=smoothstep(.41,.91,(vec4(nonPerturbedNormal,0.)*viewMatrix).y);
      if(gcGroundSeasons.y<1. && skyFacing>0.){
        vec3 at=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        vec2 site=vec2(at.x,-at.z);
        float drift=.74*driftNoise(site*.107)+.37*driftNoise(site*.49);
        ${green?`
          // The base terrain includes concrete and unvegetated areas. Tint
          // just its green component, not the whole rectangular extraction.
          float plant=${key==='grass'?'1.':'smoothstep(.005,.09,diffuseColor.g-diffuseColor.r)'};
          float luma=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
          vec3 shoots=vec3(.91,1.30,.40)*luma*(1.11+.19*drift);
          vec3 straw=vec3(1.63,.94,.32)*luma*(1.03+.47*drift);
          diffuseColor.rgb+=skyFacing*plant*(
            .66*gcGroundSeasons.x*(shoots-diffuseColor.rgb)
           +.93*gcGroundSeasons.z*(straw-diffuseColor.rgb));
        `:''}
        if(gcGroundSeasons.w>0.){
          ${street?'vec3 edge='+(hasStreetMask?'textureLod(streetEdges,site/2048.+.5,0.).rgb':'vec3(0.)')+';':''}
          float cover=clamp(${snowFraction[key]},0.,.99)*skyFacing*gcGroundSeasons.w;
          float relief=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
          // Retain roof equipment imprints, pavement seams and hedge contacts.
          float grain=driftNoise(site*1.85);
          vec3 snow=vec3(.743,.813,.897)*(.86+.19*relief+.122*drift+.087*grain);
          snow*=mix(vec3(1.),vec3(.85,.91,1.),gcGroundNight);
          snow+=vec3(.023,.009,.001)*gcGroundTwilight;
          diffuseColor.rgb=mix(diffuseColor.rgb,snow,cover);
          roughnessFactor=mix(roughnessFactor,.90,cover);
          metalnessFactor*=1.-cover;
          normal=normalize(mix(normal,nonPerturbedNormal,.72*cover));
        }
      }
    }
  `
}

const installed=new WeakSet()
// The caller owns the map-only copy, keyed by source and groundSeasonKey.
// Run after all existing map layers, before lighting and shadow evaluation.
export function seasonGround(obj,material,climate){
  const key=groundSeasonKey(obj)
  if(!key||installed.has(material))return material
  const prior=material.onBeforeCompile,program=material.customProgramCacheKey()
  material.onBeforeCompile=function(shader,renderer){
    prior.call(this,shader,renderer)
    shader.uniforms.gcGroundSeasons=climate.seasons
    shader.uniforms.gcGroundNight=climate.night
    shader.uniforms.gcGroundTwilight=climate.twilight
    const anchor='#include <clearcoat_normal_fragment_begin>'
    shader.fragmentShader=common+shader.fragmentShader.replace(anchor,
      finish(key,Boolean(shader.uniforms.streetEdges))+anchor)
  }
  material.customProgramCacheKey=()=>program+'-season-ground-'+key
  material.needsUpdate=true
  installed.add(material)
  return material
}
