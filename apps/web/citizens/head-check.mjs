// Compare the actual packed pose rows and material hook to an independent
// Walker clone fitted like the approved C preview. No WebGL context needed.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {createCrowd} from './crowd.js'
import {citizenGait} from './gait.js'
import {appearance} from './appearance.js'
import {featuredPeople} from './day-player.js'

const raw=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene:rig}=await new GLTFLoader().parseAsync(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.length),'')
const forms=[]
rig.traverse(o=>{if(o.isMesh)forms.push(o)})
for(const mesh of forms)mesh.removeFromParent()
const reference=rig.clone(true),pose=citizenGait(reference)
const head=reference.getObjectByName('Head'),rest=rig.getObjectByName('Head')
head.scale.setScalar(.75)
head.position.y-=.0155
const scene=new T.Scene(),crowd=createCrowd(scene,rig,1)
const v=new T.Vector3(),axis=new T.Vector3()
const placement=new T.Matrix4(),toCanopy=new T.Matrix4(),display=new T.Matrix4()
let minShaft=Infinity,minCanopy=Infinity,frames=0,wetFrames=0
let table
function verify(look,activity,phase,detail,wet){
  const {style,seed}=look
  crowd.begin(wet)
  crowd.add({x:14.5,y:2.3,z:-13,yaw:.7,phase,look,fade:1,activity},detail)
  crowd.end()
  const face=scene.getObjectByName('Citizen-face-'+look.face)
  const hair=scene.getObjectByName('Citizen-hair-'+look.hair)
  if(!table){
    const shader={...T.ShaderLib.standard,uniforms:{}}
    face.material.onBeforeCompile(shader)
    const code=shader.vertexShader.replace(/\s+/g,'')
    assert.ok(code.includes('if(pivotDye.x==2.){transformed*=0.75;joint[3].xyz-=atPose(5).xyz*0.0155;}transformed=(joint*vec4(transformed,1.)).xyz;'))
    table=shader.uniforms.citizenPoses.value.image.data
  }
  pose(phase,style,seed,1,activity)
  reference.updateMatrixWorld(true)
  // Column 1 of Spine is the parent Y direction; the offset must not
  // follow a head nod. The original 13-joint table stays unscaled.
  display.fromArray(table,32).scale(v.setScalar(.75))
  for(let i=0;i<3;i++)display.elements[12+i]-=.0155*table[20+i]
  for(let i=0;i<16;i++)assert.ok(Math.abs(head.matrixWorld.elements[i]-display.elements[i])<1e-6)
  assert.equal(rest.scale.y,1)
  assert.ok(Math.abs(rest.position.y-head.position.y-.0155)<1e-7)
  for(const mesh of [face,hair]){
    assert.equal(mesh.count,1)
    assert.equal(mesh.material,face.material)
    mesh.getMatrixAt(0,placement)
    assert.ok(Math.abs(placement.determinant()-look.scale**3)<1e-6)
  }
  frames++
  const sheltered=wet&&detail>.5&&activity!=='sitBench'
  const umbrella=scene.getObjectByName('RainUmbrellas')
  assert.equal(!!umbrella?.visible,sheltered)
  if(!sheltered)return
  wetFrames++
  umbrella.getMatrixAt(0,toCanopy)
  toCanopy.invert().multiply(placement).multiply(display)
  axis.set(0,.13,0).applyMatrix4(toCanopy)
  axis.y=0
  axis.normalize()
  // Two separating planes bound whole triangles, including cap brims.
  // All canopy vertices are at least 883 mm above the handle.
  for(const mesh of [face,hair]){
    const {position,pivotDye}=mesh.geometry.attributes
    for(let i=0;i<position.count;i++){
      assert.equal(pivotDye.getX(i),2)
      v.fromBufferAttribute(position,i).applyMatrix4(toCanopy)
      minShaft=Math.min(minShaft,v.dot(axis)-.018)
      minCanopy=Math.min(minCanopy,.883-v.y)
    }
  }
}
for(let style=0;style<6;style++)for(let hair=0;hair<9;hair++){
  const look={...appearance(style,hair),style,hair,face:'EFG'[(style+hair)%3]}
  for(const [activity,phase] of [['walk',0],['walk',.6],['walk',3],['walk',4.5],
    ['visit',1.2],['signal',.9],['rest',2],['bus',4],['wait',2],['sitBench',1.3]]){
    verify(look,activity,phase,1,true)
  }
}
for(const day of featuredPeople)for(const detail of [.01,.35,.5,.68,1,.3]){
  for(const activity of ['walk','board','alight','wait','sit'])verify(day.look,activity,1.57,detail,false)
}
assert.ok(minShaft>.01&&minCanopy>.05)
console.log('Citizen C head, face, eyes, hair, hats, gait, detail transitions and umbrellas passed',
  {frames,wetFrames,minShaft,minCanopy})
