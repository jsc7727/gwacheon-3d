// One illustrative occupant, never an obstacle or a stop on a walking lane.
// B_13192_Detail_Bark: centre of the five modelled Innosphere slats, in
// local WebGL metres. The placement of the bench itself is a photo estimate
// (packages/gis/innosphere-details-review.json), not a surveyed street seat.
import {MathUtils} from 'three'
import {appearance} from './appearance.js'
import {dayPattern} from '../day-pattern.js'

const look=Object.freeze({...appearance(13192,1),scale:1})
const yaw=Math.atan2(.99999975,.000703)
// Sit towards the front. The bent legs add 0.265 m to this 0.155 m offset,
// putting both ankles 0.42 m from the centre, just beyond the wooden edge.
const x=750.258875+.155*Math.sin(yaw)
const z=-254.591747+.155*Math.cos(yaw)
const y=(5.83538+5.83504)/2
const smooth=MathUtils.smoothstep

export function seatedVisitor(time,demand){
  const hour=demand?.hour??13
  const lunch=demand?.lunch??dayPattern(hour).lunch
  const day=smooth(hour,9,9.25)*(1-smooth(hour,17.75,18))
  // Longer stays at midday. Fade only across the arrival/departure boundary
  // and do not fabricate a walk through the backrest to reach the seat.
  const presence=Math.cos(time*.038)+2*lunch
  const fade=day*smooth(presence,.16,.25)
  return {x,y,z,yaw,phase:time*1.27,look,fade,activity:'sitBench',walkWeight:0,clock:time}
}
