import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'

const {smoothstep:rise}=T.MathUtils
const {sin,cos}=Math
const wave=(time,length,attack)=>rise(time,0,attack)*(1-rise(time,length-attack,length))

// Keep the phone, small lens and readable display in one instanced draw.
// Its local +Z points at the wearer's eyes and +Y is towards the earpiece.
function devices(scene,capacity){
  const positions=[],colors=[],normals=[]
  function piece(w,h,d,x,y,z,r,tint){
    const box=new RoundedBoxGeometry(w,h,d,1,r).translate(x,y,z)
    positions.push(...box.attributes.position.array)
    normals.push(...box.attributes.normal.array)
    for(let i=0;i<box.attributes.position.count;i++)colors.push(...tint)
    box.dispose()
  }
  piece(.078,.155,.011,0,0,0,.005,[.019,.032,.053])
  piece(.069,.139,.001,0,0,.0059,.0005,[.13,.48,.64])
  piece(.031,.009,.001,-.011,.045,.0067,.0004,[.80,.99,1])
  piece(.047,.006,.001,-.003,.029,.0067,.0004,[.5,.79,.9])
  piece(.023,.023,.004,.022,.059,-.006,.002,[.065,.086,.11])
  piece(.012,.012,.002,.022,.059,-.009,.001,[.004,.007,.014])
  const geometry=new T.BufferGeometry()
  for(const [key,arr] of [['position',positions],['normal',normals],['color',colors]]){
    geometry.setAttribute(key,new T.Float32BufferAttribute(arr,3))
  }
  const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.39,metalness:.19})
  const phones=new T.InstancedMesh(geometry,material,capacity)
  phones.name='CitizenPhones'
  phones.count=0
  phones.frustumCulled=false
  phones.instanceMatrix.setUsage(T.DynamicDrawUsage)
  phones.raycast=()=>{}
  scene.add(phones)
  return phones
}

// Gait owns every rest transform and always runs first. Apply only upper
// body gestures, then resolve the same planted feet in every camera.
export function socialMotion(scene,rig,capacity){
  const joint=name=>rig.getObjectByName(name)
  const head=joint('Head'),torso=joint('Spine')
  const arms=['L','R'].map(side=>({upper:joint('Upper'+side),lower:joint('Lower'+side)}))
  const arm=new T.Quaternion(),angles=new T.Euler()
  const palm=new T.Vector3(),eyes=new T.Vector3(),up=new T.Vector3(0,1,0)
  const phone=new T.Matrix4()
  let devicesMesh,grip,hand
  function begin(){if(devicesMesh)devicesMesh.count=0}
  function move(activity,style,seed,time,companion,raining,detail,fade){
    grip=null
    if(!Number.isFinite(time))return
    const clock=time+seed*13.7
    const glance=rise(detail,.12,.62)
    if(activity==='wait'||activity==='signal'){
      // Scan alternate traffic directions. Hold for a moment before
      // looking forward again, instead of continuously swinging the head.
      const t=clock%(6.4+seed)
      const turn=(wave(t,2.05,.72)-wave(t-2.55,1.71,.65))*(seed<.5?-1:1)*glance
      head.rotation.y+=turn*(raining?.35:.68)
      head.rotation.x+=.079*glance*sin(clock*.89)
      torso.rotation.y+=turn*(raining?.025:.082)
      return
    }
    if(companion&&activity==='walk'){
      const lead=companion>0,id=Math.abs(companion)
      const t=(time+id*3.13)%8
      const cue=wave(t-(lead?0:.66),lead?2.65:2.55,.8)*glance
      const turn=(id%2?1:-1)*cue*(raining?.36:1)
      torso.rotation.y+=turn*(lead?.29:.058)
      head.rotation.y+=turn*(lead?.89:.15)
      head.rotation.x-=.063*cue*(1+cos(7*t))
      if(!raining&&!lead){
        // Never move the briefcase or tote arm to make a gesture.
        const {lower}=arms[style===1?0:1]
        lower.rotation.x+=cue*(.61+.15*sin(8*t))
      }
      return
    }
    if(activity!=='bus'&&activity!=='rest'&&activity!=='sitBench')return
    // Both the briefcase and tote can occupy a hand. Rain has priority.
    if(raining||fade<.6||detail<.55||activity==='rest'&&seed>.55)return
    const t=clock%(10.6+seed*3)
    const check=wave(t,6.1,.91)*rise(detail,.55,.8)*rise(fade,.6,.87)
    if(!check)return
    hand=style===1?-1:1
    const {upper,lower}=arms[hand<0?0:1]
    const read=sin(t*5.36)*.016
    upper.quaternion.slerp(arm.setFromEuler(angles.set(.294+read,0,.082*hand)),check)
    lower.quaternion.slerp(arm.setFromEuler(angles.set(1.9-read,.39*hand,-.035*hand,'YXZ')),check)
    head.rotation.x-=(.537+read)*check
    head.rotation.y+=(-.18*hand-head.rotation.y)*check
    torso.rotation.x-=.064*check
    if(check>.28)grip=lower
  }
  function add(placement){
    if(!grip)return
    devicesMesh??=devices(scene,capacity)
    palm.set(-.05*hand,-.336,-.041).applyMatrix4(grip.matrixWorld)
    eyes.set(0,.067,-.093).applyMatrix4(head.matrixWorld)
    phone.lookAt(eyes,palm,up).setPosition(palm).premultiply(placement)
    devicesMesh.setMatrixAt(devicesMesh.count++,phone)
  }
  function end(){
    if(!devicesMesh)return
    devicesMesh.visible=devicesMesh.count>0
    if(devicesMesh.visible)devicesMesh.instanceMatrix.needsUpdate=true
  }
  return {begin,move,add,end}
}
