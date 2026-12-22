import {appearance} from '../citizens/appearance.js'
import {service} from './service.js'
import {returnService} from './return-service.js'

// Fictional passengers at the two illustrated trips. No counts or
// behaviour are inferred from GBIS. The anchors are ENU grid centres on
// RDL_SWAR_AS and the exported Road_Paving, outside RDL_RDAR_AS. The body
// fades at the kerb; there is no simulated walk through the bus door gap.
// Checks used packages/gis/transit.py and the following SHA-256 inputs:
// service.json ea79159f1f63636c5348023386d9a02d8ab8755cf6ed2264d2c482904a8570a2
// itinerary.json 3676aa7637cd23051cba696f271d29a4b190ec68247d501538c3b61dbda99fa5
// walk-grid.bin 039cd93fb68607d693c28d9e7b9754754f751e5ebe8c02685d13bb343e2d872d
// Gwacheon.glb a27cb9ad02fc2bff651e4eec4383ee3b9638545113667e505d8b9c27a3040cde
// Stationary centres are at least 2 m apart. Minimum plan clearances:
// 0.806 m to sidewalk boundary, 1.177 m to the named commuter paths,
// 1.903 m to ambient paths, 1.580 m to simulated vehicle sweeps, 1.706 m
// to new posts and 1.294 m to retained obstacle geometry. All five cells
// cost 1. Ground heights follow the actual GLB triangle, within 0.01 mm.
// Each row: east, north, elevation minus 55 m, appearance ID, first/last
// simulated seconds relative to 08:10. No mutable clock or frame cache.
const boarding=[
  [-237.5,-428.5,-10.27011,612,0,146],
  [-237.5,-430.5,-10.28769,613,14,161],
  [-235.5,-422.5,-10.22088,624,37,173]
]
const alighting=[
  [-112.5,-2.5,5.41168,615,612,703],
  [-108.5,4.5,5.62580,616,627,720]
]
// The return run is isolated from ordinary traffic. These five ENU cells
// were separately checked against the reverse itinerary, the extended bus
// envelope, active poles and the intersection of both sidewalk polygons.
// They mark waiting points, not physical exits or a walk to the door.
const returnBoarding=[
  [-189.5,-65.5,-1.78529,617,0,144],
  [-191.5,-66.5,-1.90801,623,16,157],
  [-187.5,-63.5,-1.64549,619,35,173]
]
const returnAlighting=[
  [-282.5,-430.5,-10.14793,618,604,653],
  [-282.5,-427.5,-10.12232,622,615,660]
]
function ease(t){
  t=Math.min(1,Math.max(0,t))
  return t*t*(3-2*t)
}

export function queueVisitors(hour){
  if(!Number.isFinite(hour))return []
  const evening=hour>=18
  const seconds=Math.round((hour*60-(evening?1090:490))*60*1e6)/1e6
  if(seconds<=0||seconds>=(evening?660:720))return []
  const exit=seconds>=600
  const stop=(evening?returnService:service).stops[Number(exit)]
  const [e,n]=stop.door
  const visitors=[]
  const slots=evening?(exit?returnAlighting:returnBoarding):(exit?alighting:boarding)
  for(const [x,north,y,id,start,end] of slots){
    if(seconds<=start||seconds>=end)continue
    const look=appearance(id,0)
    const fade=Math.min(ease((seconds-start)/9),ease((end-seconds)/8))
    const phase=look.seed*Math.PI*2+seconds*.11
    const yaw=Math.atan2(e-x,north-n)+.09*Math.sin(phase)+
      (exit?1.15*ease((seconds-start-8)/27):.42*(1-ease((seconds-100)/20)))
    visitors.push({visitorIndex:id-612,x,y,z:-north,yaw,fade,walkWeight:0,phase,
      activity:exit?'alight':seconds>=120?'board':'wait',look})
  }
  return visitors
}
