import {Euler,Quaternion} from 'three'
import {holdStrap} from '../walk/outfits/cardigan.js'

const stride=.63,ankle=.093
const {PI,sin,cos,hypot,atan2}=Math
const acos=x=>Math.acos(Math.max(-1,Math.min(1,x)))

// Input is travelled metres * PI / .63. All motion is in the original
// Walker frame (+Y up, -Z forward). Placement and matrix updates belong to
// the caller. No previous frame, playback rate or instance order is needed.
export function citizenGait(group){
  const joint=name=>group.getObjectByName(name)
  const hips=joint('Hips'),spine=joint('Spine'),head=joint('Head')
  const legs=['L','R'].map(side=>{
    const thigh=joint('Thigh'+side),shin=joint('Shin'+side),shoe=joint('Shoe'+side)
    return {thigh,shin,shoe,upper:joint('Upper'+side),lower:joint('Lower'+side),
      a:shin.position.length(),b:shoe.position.length()}
  })
  const inverseHip=new Quaternion(),leg=new Quaternion(),angles=new Euler()
  let grip
  return function pose(phase,style,seed=.5,walkWeight=1,activity='walk'){
    // A pause near a bench is still a standing pose. Only a placement
    // explicitly tied to a seat requests 'sit'; the origin stays on grade.
    const bench=activity==='sitBench'
    const seated=activity==='sit'||bench,resting=activity==='rest'
    const weight=activity==='walk'?Math.max(0,Math.min(1,walkWeight)):0
    const idle=1-weight
    const q=((phase/PI)%2+2)%2,t=q%1
    const swing=cos(phase),shift=sin(phase),lift=sin(PI*t)**2
    const character=seed-.5,lean=(style===3?.077:style===5?.033:.054)+character*.022
    const rocking=.065+character*.019
    const breath=sin(phase+seed*2*PI)
    const idleLean=seated?.153:resting?.063:.024
    const glance=activity==='bus'?.51:activity==='visit'?.33:resting?.28:.13
    const gaze=activity==='signal'?.083:activity==='visit'?.107:seated?-.06:0
    hips.position.x=-(.018+character*.007)*shift*weight+idle*character*(resting?.042:.015)
    // The Innosphere slats are 0.47972 m above the walking surface.
    // Account for the depth of the fitted denim seat below the hip joint.
    hips.position.y=(.874+(.052+character*.009)*lift)*weight+(bench?.60065:seated?.535:.942)*idle
    hips.rotation.set(0,-rocking*swing*weight,0)
    spine.rotation.set((-lean-.012*lift)*weight-(idleLean+.006*breath)*idle,
      (rocking+.081)*swing*weight+.038*character*idle,.015*shift*weight-.018*character*idle)
    head.rotation.set((lean+.017+.014*sin(2*phase+.5))*weight+(idleLean+gaze+.009*breath)*idle,
      (-.056*swing+.034*breath)*weight+glance*character*idle,-.012*shift*weight)
    inverseHip.copy(hips.quaternion).invert()

    for(let i=0;i<2;i++){
      const {thigh,shin,shoe,upper,lower,a,b}=legs[i]
      const planted=i===Math.floor(q)
      // During stance the ankle travels back exactly as far as the actor
      // moves forward. A cubic swing matches that velocity at both ends.
      const side=i===0?-1:1
      const plantZ=bench?-.265:seated?-.50+side*.052*character:side*character*(resting?.112:.055)
      const z=stride*(planted?t-.5:.5+t*(1+t*(-6+4*t)))*weight+idle*plantZ
      const rise=planted?0:lift*(.115+character*.021)*(1.15-.3*t)*weight
      const x=thigh.position.x,yaw=hips.rotation.y
      const dx=x-hips.position.x-x*cos(yaw),dz=z+x*sin(yaw)
      const drop=hips.position.y-ankle-rise
      const down=hypot(dx,drop),length=hypot(down,dz)
      // Solve the actual unequal shin and thigh lengths. Counter hip yaw
      // and lateral shift, then restore a level planted sole.
      const bend=acos((a*a+length*length-b*b)/(2*a*length))
      const flex=-acos((length*length-a*a-b*b)/(2*a*b))
      leg.setFromEuler(angles.set(atan2(-dz,down)+bend,0,atan2(dx,drop),'ZXY'))
      thigh.quaternion.multiplyQuaternions(inverseHip,leg)
      shin.rotation.set(flex,0,0)
      shoe.rotation.set(rise*(2.2*t-1.36),0,0)
      shoe.quaternion.premultiply(leg.multiply(shin.quaternion).invert())

      const beat=side*swing
      const carrying=style===5&&i===0
      const arc=carrying?.095:(style===4?.32:.395)+.085*character
      if(seated&&!carrying){
        // Bring the elbows forward, then angle the forearms in over the lap.
        upper.rotation.set(.305+side*.043,0,-side*.109)
        lower.rotation.set(1.17+side*.063,side*.15,-side*.082)
      }else{
        const bend=carrying?.062:.298-.095*beat+.048*character
        upper.rotation.set(beat*arc*weight-(carrying?.031:.103)+idle*(seated?.198:.039),
          0,side*(carrying?.124:.061))
        lower.rotation.set(bend*weight+idle*(carrying?.052:resting?.356:.204),0,0)
      }
    }
    if(style===1){
      // Both strap and shoulder are in Spine space. Solve the grip once
      // for this rig, then reuse it even as the parent torso turns.
      const {upper,lower}=legs[1]
      if(!grip){
        holdStrap(group)
        grip=[upper.quaternion.clone(),lower.quaternion.clone()]
      }else{
        upper.quaternion.copy(grip[0])
        lower.quaternion.copy(grip[1])
      }
    }
  }
}
