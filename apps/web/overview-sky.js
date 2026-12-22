import {DataTexture,LinearFilter,LinearMipmapLinearFilter,MathUtils,RepeatWrapping,Vector3,Vector4} from 'three'
import {lighting} from './climate.js'

// A single seamless density field and its slopes. Reuse it at different
// scales and velocities; no decoded image, render target or per-frame bake.
function cloudField(){
  const n=256,mask=n-1,count=n*n
  const density=new Float32Array(count),lattice=new Float32Array(count)
  const bytes=new Uint8Array(4*count)
  let seed=47107
  for(let i=0;i<count;i++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0
    lattice[i]=seed/4294967296
  }
  const smooth=t=>t*t*(3-2*t)
  // Broad mass, rounded billows, fine wisps. Every octave tiles exactly.
  for(const [cells,gain] of [[4,.40],[8,.24],[16,.16],[32,.105],[64,.06],[128,.035]]){
    const edge=cells-1,scale=cells/n
    for(let j=0;j<n;j++){
      const y=j*scale,k=y|0,t=smooth(y-k),a=k*cells,b=((k+1)&edge)*cells
      for(let i=0;i<n;i++){
        const x=i*scale,l=x|0,s=smooth(x-l),r=(l+1)&edge
        const v=(lattice[a+l]*(1-s)+lattice[a+r]*s)*(1-t)+
          (lattice[b+l]*(1-s)+lattice[b+r]*s)*t
        const billow=1-Math.abs(v-.52)*1.42
        density[j*n+i]+=gain*(cells<8?v:.68*v+.32*billow)
      }
    }
  }
  const encode=t=>Math.round(255*Math.max(0,Math.min(1,t)))
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const i=y*n+x
    const dx=density[y*n+((x+1)&mask)]-density[y*n+((x-1)&mask)]
    const dy=density[((y+1)&mask)*n+x]-density[((y-1)&mask)*n+x]
    bytes[i*4]=encode(density[i])
    bytes[i*4+1]=encode(.5+4*dx)
    bytes[i*4+2]=encode(.5+4*dy)
    bytes[i*4+3]=encode(lattice[i])
  }
  const field=new DataTexture(bytes,n,n)
  field.wrapS=field.wrapT=RepeatWrapping
  field.generateMipmaps=true
  field.magFilter=LinearFilter
  field.minFilter=LinearMipmapLinearFilter
  field.needsUpdate=true
  return field
}

// Called only for the far-depth branch in the aerial colour/depth copy.
// Work in linear light. Three applies the output transfer function once.
export const skyFragment=`
  uniform sampler2D gcVapour;
  uniform vec4 gcSkyPlane, gcSkyLight, gcSkyPhase, gcSkySeasons;
  uniform vec3 gcSkyWeather;
  float gcStarSeed(vec2 q){
    vec3 h=fract(q.xyx*vec3(.1031,.11369,.13787));
    h+=dot(h,h.yzx+19.19);
    return fract((h.x+h.y)*h.z);
  }
  vec3 gcOverviewSky(vec2 uv,vec3 original){
    float amount=gcSkyPlane.z;
    if(amount<.001)return original;
    float aspect=gcSkyPlane.x;
    float texel=gcSkyPlane.y;
    float twilight=gcSkyLight.z,night=gcSkyLight.w;
    float yaw=gcSkyPhase.x,drift=gcSkyPhase.y;
    float wide=gcSkyPhase.z;
    float rain=gcSkyWeather.x,snow=gcSkyWeather.y,mist=gcSkyWeather.z;
    float cloudiness=clamp(.89*rain+.69*snow+.79*mist,0.,1.);
    float pale=dot(gcSkySeasons,vec4(.16,.03,.08,.24));
    float horizon=.58+.11*(1.-wide)+.08*(gcSkyPlane.w-.62);
    float height=uv.y-horizon;
    float high=clamp(height/(1.-horizon),0.,1.);
    vec2 metric=vec2((uv.x-.5)*aspect,height);
    vec2 sunDelta=(uv-gcSkyLight.xy)*vec2(aspect,1.);
    float distanceSun=length(sunDelta);
    float moon=smoothstep(.47,.88,night);
    float eclipse=1.-.96*cloudiness;
    float radius=max(9.*texel,(.021+.008*wide+.004*twilight)*min(1.,aspect*1.48));
    float orbit=distanceSun/radius;
    float warm=twilight*(1.-moon);
    float dark=smoothstep(.08,.99,night);
    vec3 solar=mix(mix(vec3(1.,.9,.68),vec3(1.,.48,.14),warm),vec3(.43,.59,.86),moon);
    vec3 upper=mix(vec3(.032,.222,.542),vec3(.293,.41,.56),pale);
    upper=mix(upper,vec3(.118,.141,.307),twilight);
    upper=mix(upper,vec3(.004,.009,.036),dark);
    vec3 air=mix(vec3(.79,.896,.954),vec3(1.,.449,.194),twilight);
    air=mix(air,vec3(.04,.079,.173),dark);
    // A small warm stratum near the horizon and cool air below the city.
    float perspective=1.-pow(1.-high,1.53);
    vec3 colour=mix(air,upper,perspective);
    colour+=vec3(.24,.053,.025)*warm*exp(-11.*abs(high-.24));
    float valley=1.-exp(3.3*min(height,0.));
    vec3 lower=mix(vec3(.417,.65,.822),vec3(.283,.294,.481),twilight);
    lower=mix(lower,vec3(.006,.019,.058),dark);
    colour=mix(colour,lower,valley);
    colour+=eclipse*solar*(.23+.31*warm-.16*moon)*exp(-5.*distanceSun);
    // At night each star belongs to a fixed sky cell. No random shimmer.
    if(moon>.01&&height>.0){
      vec2 point=metric*43.+vec2(192.*yaw,0.);
      vec2 cell=floor(point);
      cell.x=mod(cell.x,192.);
      float seed=gcStarSeed(cell);
      vec2 at=.13+.74*vec2(gcStarSeed(cell+18.),gcStarSeed(cell+44.));
      float r=length(fract(point)-at)/max(.032,43.*texel);
      float star=smoothstep(.90,.998,seed)*exp(-1.65*r*r);
      colour+=vec3(.69,.83,1.)*star*moon*smoothstep(.0,.12,height)*eclipse;
    }
    // Three depth layers share the same tile. The thin veil moves more
    // slowly and shears towards the horizon; the lower bank softens into
    // the light scattered below the floating map.
    float above=smoothstep(-.11,.14,height);
    vec2 q=metric*vec2(.69,1.21)+vec2(yaw-drift+.17,.32);
    q.x+=.14*height;
    vec3 base=textureLod(gcVapour,q,.45).rgb;
    vec2 curl=base.gb-.5;
    vec2 puff=vec2(2.0*q.x+.51,1.68*q.y+drift*.53)+.021*curl;
    vec3 small=textureLod(gcVapour,puff,.12).rgb;
    float ripple=0.;
    float scatter=0.;
    if(gcSkyPhase.w>.5){
      vec2 fine=puff*3.+vec2(.42+drift*1.15,.31);
      ripple=textureLod(gcVapour,fine,.34).r-.5;
      // Compare with the neighbouring mass along the incident ray.
      // A neighbouring lobe occludes the lower, lee side of each puff.
      vec2 lightward=vec2(.0,.023)-.042*sunDelta/max(.01,distanceSun);
      scatter=clamp(4.9*(base.r-textureLod(gcVapour,q+lightward,1.25).r),-.63,.63);
    }
    float bevel=clamp(.76*base.r+.24*small.r+.15*ripple,0.,1.);
    float side=smoothstep(.18,.55,abs(uv.x-.5));
    float opening=1.-smoothstep(.047,.23,distanceSun);
    float density=bevel+.049*side+.025*gcSkySeasons.y+.135*cloudiness
      -.259*opening*(1.-cloudiness)-.052*(1.-above);
    float coverage=smoothstep(.47,.61,density);
    float mass=smoothstep(.48,.78,density);
    vec2 toLight=-sunDelta/max(.0001,distanceSun);
    vec2 edgeLight=normalize(toLight+vec2(.001,.81));
    float facing=clamp(.5-dot(.8*curl+.41*(small.gb-.5),edgeLight),.0,1.);
    float silver=(1.-smoothstep(.476,.582,density))*smoothstep(.417,.49,density);
    float veil=textureLod(gcVapour,metric*vec2(.52,2.81)+vec2(yaw-.34*drift,.87),.86).r;
    float streak=smoothstep(.46,.74,veil)*(.14+.19*above)*(1.-.78*opening);
    vec3 shade=mix(vec3(.389,.548,.731),vec3(.208,.163,.262),twilight);
    vec3 lit=mix(vec3(1.,.985,.941),vec3(1.,.58,.32),twilight);
    shade=mix(shade,vec3(.012,.022,.049),dark);
    lit=mix(lit,vec3(.093,.16,.288),dark);
    float sunward=exp(-3.8*distanceSun);
    vec3 mistLight=mix(shade,lit,.86);
    colour=mix(colour,mistLight,streak);
    float relief=clamp(.51+.78*(facing-.5)+.21*high+.34*silver-.26*mass+.12*ripple+.25*scatter,0.,1.);
    vec3 cloud=mix(shade,lit,relief);
    cloud+=solar*silver*sunward*.66*eclipse;
    cloud=mix(air,cloud,.66+.34*smoothstep(.02,.31,abs(height)));
    colour=mix(colour,cloud,coverage*(.46+.49*above)*(.78+.22*wide));
    // Bright hard core, one narrow aureole and a diffuse forward halo.
    float windowLight=eclipse*(1.-.89*coverage);
    float rim=1.-smoothstep(radius-texel,radius+texel,distanceSun);
    float halo=.61*exp(-.59*orbit)+.19*exp(-.106*orbit);
    colour+=solar*halo*windowLight*(1.-.61*moon);
    if(rim>0.){
      float rock=textureLod(gcVapour,sunDelta/radius*.23+.74,.4).r;
      vec3 core=mix(vec3(2.4,2.06,1.55),vec3(2.08,1.21,.51),warm);
      vec3 lunar=vec3(.82,.907,1.)*(.9+.42*(rock-.5)-.34*orbit*orbit);
      colour=mix(colour,mix(core,lunar,moon),rim*windowLight);
    }
    vec3 overcast=mix(vec3(.255,.343,.445),vec3(.666,.711,.768),snow+.24*mist);
    overcast=mix(overcast,vec3(.023,.048,.094),dark);
    colour=mix(colour,overcast,cloudiness*(.55+.23*mist+.12*mass));
    // Subtle quantisation noise for the long dusk gradient.
    colour*=1.+(gcStarSeed(gl_FragCoord.xy)-.5)*.009;
    return mix(original,colour,amount);
  }
`

const {smoothstep,clamp}=MathUtils
export function overviewSky(env,compact=false){
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')??{matches:false}
  const plane=new Vector4(1,1/720,0,0),light=new Vector4(),phase=new Vector4()
  const uniforms={
    gcVapour:{value:null},gcSkyPlane:{value:plane},gcSkyLight:{value:light},gcSkyPhase:{value:phase},
    gcSkyWeather:env?.weather??{value:new Vector3()},gcSkySeasons:env?.seasons??{value:new Vector4(0,1,0,0)}
  }
  const axis=new Vector3()
  let allowed=false,width=1,height=1,angle=0,night=0,twilight=0
  function tick(camera,time){
    const on=allowed&&camera?.isOrthographicCamera
    plane.z=on?1-smoothstep(camera.zoom,.74,1.35):0
    if(!plane.z)return
    const wide=1-smoothstep(camera.zoom,.45,1.03)
    axis.set(1,0,0).applyQuaternion(camera.quaternion)
    const yaw=Math.atan2(-axis.z,axis.x)
    const tilt=axis.set(0,0,-1).applyQuaternion(camera.quaternion)
    plane.w=clamp(-tilt.y,0,1)
    const side=Math.sin(angle-yaw)
    const portrait=width<height
    const clearance=width<=720?114:77
    const altitude=Math.max(clearance/height+.027,portrait?.196:.12)
    const y=Math.min(.42,altitude+wide*(.027+.046*twilight+.009*uniforms.gcSkySeasons.value.w))
    // The northern edge of the district rises towards the right in the
    // home pose. Leave space there at dawn, then reveal the full arc as
    // the miniature recedes. A shallow landscape phone uses the left sky.
    const central=.356+.022*side+wide*(.146+.159*side)
    const open=width<=720?1:1-smoothstep(width/height,1.5,1.88)
    const room=portrait?1:smoothstep(height,465,690)*(.76+.24*open)
    const x=MathUtils.lerp(.091+.023*side+.029*wide,central,room)
    light.set(x,1-y,twilight,night)
    phase.set(yaw/Math.PI*.5,reduced.matches?0:time*.0037,wide,compact?0:1)
  }
  function update(camera,w,h,enabled=true){
    allowed=enabled&&w>0&&h>0
    width=w;height=h
    if(allowed){
      plane.x=w/h;plane.y=1/h
      const state=lighting(env?.hour?.value??13)
      night=state.night
      twilight=state.twilight
      angle=Math.atan2(state.direction.x,state.direction.z)
    }
    tick(camera,0)
    if(plane.z>0)uniforms.gcVapour.value??=cloudField()
  }
  return {uniforms,update,tick,get visible(){return plane.z>0}}
}
