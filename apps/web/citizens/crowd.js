import {umbrellas} from '../weather/umbrella.js'
import * as T from 'three'
import {citizenGait} from './gait.js'
import {citizenGeometry,joints} from './geometry.js'
import {headScale,headDrop} from './proportions.js'
import {socialMotion} from './social.js'

// A row contains the 13 Walker transforms, five linear colours, the two
// screen-door thresholds and the angles needed by the flexible shirt hems.
// Every visible body, face and hair batch reads the same small pose table.
const stride=13*4+7
const vert=`
uniform highp sampler2D citizenPoses;
attribute vec2 pivotDye;
attribute float citizenRow;
varying vec2 citizenFade;
vec4 atPose(int k){
  return texelFetch(citizenPoses,ivec2(k,int(citizenRow)),0);
}
mat4 jointPose(int k){
  return mat4(atPose(k),atPose(k+1),atPose(k+2),atPose(k+3));
}
`
const deform=`
  vec4 hem=atPose(58);
  // The same shirt lift and trouser containment as the hero mesh, evaluated
  // per instance without modifying any shared vertex buffer.
  if(hem.z==0. && pivotDye.x==1. && position.y<.115){
    float q=position.z<0.?1.:-1.;
    vec2 amount=smoothstep(vec2(.02),vec2(1.22),q*hem.xy);
    float lift=mix(amount.x,amount.y,smoothstep(-.082,.082,position.x));
    float shape=smoothstep(0.,.222,.115-position.y);
    float raised=lift*shape*(.44+.56*smoothstep(.018,.107,abs(position.z)));
    transformed+=vec3(position.x*.087*shape*lift,.114*raised,-q*.067*raised);
  }
  // The neck, face, eyes, hair and headwear all follow Head (2).
  // Translate on Spine's Y axis, not the tilted local gaze axis. The
  // uniform head scale leaves normals and the shared pose table intact.
  if(pivotDye.x==2.){
    transformed*=${headScale};
    joint[3].xyz-=atPose(5).xyz*${headDrop};
  }
  transformed=(joint*vec4(transformed,1.)).xyz;
  if(hem.z==2. && (pivotDye.x==0. || pivotDye.x==3. || pivotDye.x==4.) && position.y>-.24){
    mat4 chest=jointPose(4);
    vec3 local=transpose(mat3(chest))*(transformed-chest[3].xyz);
    float t=smoothstep(-.197,-.119,local.y)*smoothstep(-.24,-.122,position.y);
    float r=length(local.xz/vec2(.173,.116));
    local.xz*=mix(1.,1./max(1.,r),t);
    transformed=(chest*vec4(local,1.)).xyz;
  }
`
function surface(poses){
  const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.79,side:T.DoubleSide})
  m.customProgramCacheKey=()=> 'street-citizens-2'
  m.onBeforeCompile=shader=>{
    shader.uniforms.citizenPoses={value:poses}
    shader.vertexShader=vert+shader.vertexShader
      .replace('#include <color_vertex>',`
        #include <color_vertex>
        citizenFade=atPose(57).xy;
        if(pivotDye.y>0.)vColor.rgb*=atPose(51+int(pivotDye.y)).rgb;
      `)
      .replace('#include <beginnormal_vertex>',`
        #include <beginnormal_vertex>
        mat4 joint=jointPose(4*int(pivotDye.x));
        objectNormal=mat3(joint)*objectNormal;
      `)
      .replace('#include <begin_vertex>','#include <begin_vertex>\n'+deform)
    shader.fragmentShader='varying vec2 citizenFade;\n'+shader.fragmentShader
      .replace('#include <alphatest_fragment>',`
        float pattern=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
        if(pattern<citizenFade.x||pattern>=citizenFade.y)discard;
      `)
  }
  return m
}

export function createCrowd(scene,rig,capacity){
  const gait=citizenGait(rig)
  const social=socialMotion(scene,rig,capacity)
  const pivots=joints.map(name=>rig.getObjectByName(name))
  const table=new Float32Array(capacity*stride*4)
  const poses=new T.DataTexture(table,stride,capacity,T.RGBAFormat,T.FloatType)
  const paint=surface(poses)
  const models=new Map(),placement=new T.Matrix4()
  const rainGear=umbrellas(scene,capacity)
  let count=0,raining=false
  function batch(part,id){
    const key=part+'-'+id
    if(!models.has(key)){
      const geometry=citizenGeometry(rig,part,id)
      const index=new T.InstancedBufferAttribute(new Float32Array(capacity),1)
      index.setUsage(T.DynamicDrawUsage)
      geometry.setAttribute('citizenRow',index)
      const mesh=new T.InstancedMesh(geometry,paint,capacity)
      mesh.name='Citizen-'+key
      mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
      mesh.raycast=()=>{}
      mesh.frustumCulled=false
      mesh.count=0
      mesh.visible=false
      models.set(key,mesh)
      scene.add(mesh)
    }
    return models.get(key)
  }
  function submit(mesh){
    mesh.geometry.attributes.citizenRow.setX(mesh.count,count)
    mesh.setMatrixAt(mesh.count++,placement)
  }
  function begin(wet=false){
    raining=wet
    rainGear.begin()
    social.begin()
    count=0
    for(const mesh of models.values())mesh.count=0
  }
  function add({x,y,z,yaw,phase,look,fade,walkWeight=1,activity='walk',clock,companion},detail){
    if(detail<=0||count===capacity||fade<=0)return 0
    const {scale,style,seed}=look
    gait(phase,style,seed,walkWeight,activity)
    social.move(activity,style,seed,clock,companion,raining,detail,fade)
    const sheltered=raining&&detail>.5&&fade>.6&&activity!=='sitBench'
    if(sheltered)rainGear.carry(rig,style)
    rig.updateMatrixWorld(true)
    const offset=count*stride*4
    for(let i=0;i<pivots.length;i++)pivots[i].matrixWorld.toArray(table,offset+16*i)
    look.jacket.toArray(table,offset+208)
    look.trousers.toArray(table,offset+212)
    look.detail.toArray(table,offset+216)
    look.hairTint.toArray(table,offset+220)
    look.hands.toArray(table,offset+224)
    table[offset+228]=fade*(1-detail)
    table[offset+229]=fade
    table[offset+232]=pivots[3].rotation.x
    table[offset+233]=pivots[4].rotation.x
    table[offset+234]=style
    // The old distant actor looks along +Z, Walker looks along -Z.
    placement.makeRotationY(yaw+Math.PI).setPosition(x,y,z)
    for(const n of [0,1,2,4,5,6,8,9,10])placement.elements[n]*=scale
    if(sheltered)rainGear.add(rig,style,seed,placement)
    social.add(placement)
    submit(batch('body',style))
    submit(batch('face',look.face))
    submit(batch('hair',look.hair))
    count++
    return detail
  }
  function end(){
    rainGear.end()
    social.end()
    if(count)poses.needsUpdate=true
    for(const mesh of models.values()){
      mesh.visible=mesh.count>0
      if(!mesh.visible)continue
      mesh.instanceMatrix.needsUpdate=true
      mesh.geometry.attributes.citizenRow.needsUpdate=true
    }
  }
  return {begin,add,end,get count(){return count},get batches(){return models.size}}
}
