// galhyeon-whole/r1/inspection.json, piers[].part and localXY, measured
// from the web study GLB. EPSG:5186 east/north metres from (198450,534750).
// These are mesh coordinates (<=0.00001 m from fit), not survey accuracy.
// P1 numbering and the entire bridge placement remain estimates. The P6
// check ray differs by ~1.70 m (packages/gis/galhyeon-p6-review.json).
export const columnSource='3b5d11d404469a2e899875408edaca4db915bfbb18070809f1b2a2672b27dbd3'
// apps/blender/galhyeon_piers.py: 1.010 m stem and 0.014 m lower collar.
// Round outwards around the existing 64-sided footprint, never the cap.
export const columnRadius=1.024
export const columns=[
  [-382.31045,-80.01637], // P1_Left_Column
  [-388.60416,-94.65193], // P1_Right_Column
  [-356.59847,-96.26842], // P2_Left_Column
  [-363.27336,-110.77537], // P2_Right_Column
  [-332.37039,-113.43602], // P3_Left_Column
  [-338.25303,-128.39678], // P3_Right_Column
  [-302.39802,-132.73680], // P4_Left_Column
  [-308.52336,-147.45579], // P4_Right_Column
  [-272.87031,-151.52242], // P5_Left_Column
  [-279.17370,-166.15739], // P5_Right_Column
  [-235.81115,-176.21790], // P6_Left_Column
  [-242.18586,-190.78591], // P6_Right_Column
  [-181.15505,-211.39899], // P7_Left_Column
  [-187.52976,-225.96700], // P7_Right_Column
  [-143.48829,-236.17982], // P8_Left_Column
  [-149.91192,-250.74297], // P8_Right_Column
  [-109.58622,-258.35609], // P9_Left_Column
  [-115.81898,-273.02514], // P9_Right_Column
  [-76.27081,-279.74665], // P10_Left_Column
  [-82.38039,-294.48236], // P10_Right_Column
  [-38.01532,-304.33351], // P11_Left_Column
  [-44.48748,-318.85350], // P11_Right_Column
  [-0.76121,-328.87093], // P12_Left_Column
  [-7.13139,-343.47526], // P12_Right_Column
]

// The 0.96 x 1.16 m contact shadow at the largest resident scale (1.035)
// extends 0.7793 m at a corner. This also contains the animated figure.
const keepOut=columnRadius+.80
const minLength=15 // packages/gis/walk.py uses this minimum for resident lanes.

// Preserve the original index for phase and speed. Decide once, before the
// first walking frame, so asynchronous bridge loading never teleports a walker.
export function residentRoutes(lanes){
  const routes=[]
  lanes.forEach(([x,y,a,b],i)=>{
    const dx=a-x,dy=b-y,length=Math.hypot(dx,dy)
    const blocked=[]
    for(const [cx,cy] of columns){
      const u=cx-x,v=cy-y
      const side=(u*dy-v*dx)/length
      if(Math.abs(side)>=keepOut)continue
      const along=(u*dx+v*dy)/length
      const half=Math.sqrt(keepOut**2-side**2)
      const start=Math.max(0,along-half),end=Math.min(length,along+half)
      if(start<end)blocked.push([start,end])
    }
    const route={x,y,dx,dy,length,rate:1.03+.09*(i%6),i}
    if(!blocked.length){routes.push(route);return}
    let cursor=0,offset=0,span=0
    blocked.sort((a,b)=>a[0]-b[0])
    for(const [start,end] of [...blocked,[length,length]]){
      if(start-cursor>span){offset=cursor;span=start-cursor}
      cursor=Math.max(cursor,end)
    }
    // Keep one continuous run on the same line. Lane 136 at P6-L has
    // only ~12.6 m left, so this version suppresses just that animation.
    if(span>=minLength)routes.push({...route,x:x+dx*offset/length,y:y+dy*offset/length,
      dx:dx*span/length,dy:dy*span/length,length:span})
  })
  return routes
}
