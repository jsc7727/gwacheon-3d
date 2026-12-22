// Overview-only seasonal studies. Clusters follow the existing foliage surface
// in world metres. They do not classify species or add planting geometry.
const installed=new WeakSet()
export const foliage= `
  varying float gcLeafMask;
  uniform vec4 gcLeafSeasons;
  uniform float gcLeafNight;
  uniform float gcLeafTwilight;

  float gcLeafHash(vec2 p){
    vec3 v=fract(p.xyx*vec3(.1031,.11369,.13787));
    v+=dot(v,v.yzx+19.19);
    return fract((v.x+v.y)*v.z);
  }
  float gcLeafNoise(vec2 p){
    vec2 cell=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(gcLeafHash(cell),gcLeafHash(cell+vec2(1.,0.)),f.x),
               mix(gcLeafHash(cell+vec2(0.,1.)),gcLeafHash(cell+1.),f.x),f.y);
  }

  vec3 gcSeasonalLeaves(vec3 base,vec3 world,float up){
    // Broad patches vary with position and the model's own green hue.
    // Retain the light and dark variation from the original leaf clusters.
    vec2 surface=world.xz+world.y*vec2(.417,-.273);
    float stand=gcLeafNoise(world.xz*.037);
    float crown=gcLeafNoise(world.xz*.121+vec2(17.4,-6.2));
    float hue=clamp(base.r/max(.005,base.g),0.,1.);
    float tone=clamp(.41*stand+.42*crown+.17*hue,0.,1.);
    float relief=clamp(sqrt(max(0.,base.g)*5.65),.38,1.42);
    float fine=1.-smoothstep(.10,1.15,length(fwidth(world)));
    float tuft=mix(.5,gcLeafNoise(surface*1.34),fine);
    float blueHour=clamp(gcLeafNight+.36*gcLeafTwilight,0.,1.);
    vec3 colour=base*gcLeafSeasons.y;

    if(gcLeafSeasons.x>0.){
      vec3 bud=mix(vec3(.064,.189,.039),vec3(.324,.504,.112),tone);
      // A few pale flowering patches, concentrated on outward-facing leaves.
      float bloom=smoothstep(.63,.8,.64*stand+.36*crown);
      bloom*=smoothstep(-.65,.4,up+.58*tuft);
      vec3 petals=mix(vec3(.58,.251,.31),vec3(.93,.73,.72),tuft);
      colour+=gcLeafSeasons.x*relief*mix(bud,petals,bloom);
    }
    if(gcLeafSeasons.z>0.){
      float change=tone+.115*(tuft-.5);
      vec3 amber=mix(vec3(.26,.031,.014),vec3(.53,.128,.02),smoothstep(.28,.55,change));
      amber=mix(amber,vec3(.683,.414,.066),smoothstep(.52,.78,change));
      // Keep some deep greens in the darker stands.
      colour+=gcLeafSeasons.z*mix(base*.76,amber*relief,smoothstep(.22,.4,change));
    }
    if(gcLeafSeasons.w>0.){
      float wood=1.-smoothstep(.018,.109,abs(tuft-.48));
      float frost=smoothstep(-.03,.61,up+.48*(tuft-.5)+.20*(stand-.5));
      frost*=1.-.57*wood*fine;
      vec3 branches=mix(vec3(.043,.034,.028),base*.36,.34+.48*stand);
      vec3 snow=mix(vec3(.785,.832,.868),vec3(.544,.65,.81),blueHour);
      colour+=gcLeafSeasons.w*mix(branches*relief,snow*(.61+.34*relief),frost);
    }
    // All seasons still use the scene's real lights, shadows and exposure.
    return colour;
  }
`

export function seasonFoliage(material,climate){
  if(installed.has(material))return material
  const key=material.customProgramCacheKey()
  const crown=material.isMeshLambertMaterial&&key.startsWith('overview-crown')
  if(!crown&&!(material.isMeshStandardMaterial&&/^Leaf\d+$/.test(material.name)))return material
  const previous=material.onBeforeCompile
  material.customProgramCacheKey=()=>key+'-season-foliage'
  material.onBeforeCompile=function(shader,renderer){
    previous.call(this,shader,renderer)
    shader.uniforms.gcLeafSeasons=climate.seasons
    shader.uniforms.gcLeafNight=climate.night
    shader.uniforms.gcLeafTwilight=climate.twilight
    // Both original and peripheral crowns have brown forks. Test the raw
    // vertex colour before any instance tint turns those forks green.
    shader.vertexShader='varying float gcLeafMask;\n'+shader.vertexShader.replace('#include <color_vertex>',`
      #include <color_vertex>
      gcLeafMask=1.;
      #if defined(USE_COLOR) || defined(USE_COLOR_ALPHA)
        gcLeafMask=step(color.r,color.g+.003);
      #endif
    `)
    // Place this after the existing crown noise and cut-outs. Pure summer
    // bypasses the entire effect, including all extra noise samples.
    shader.fragmentShader=foliage+shader.fragmentShader.replace('#include <normal_fragment_begin>',`
      #include <normal_fragment_begin>
      if(gcLeafSeasons.y<1.){
        vec3 gcLeafWorld=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        float gcLeafUp=dot(normal,viewMatrix[1].xyz);
        vec3 gcNewLeaf=gcSeasonalLeaves(diffuseColor.rgb,gcLeafWorld,gcLeafUp);
        diffuseColor.rgb=mix(diffuseColor.rgb,gcNewLeaf,gcLeafMask);
      }
    `)
  }
  installed.add(material)
  material.needsUpdate=true
  return material
}
