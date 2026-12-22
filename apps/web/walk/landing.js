import {loadGrid} from './grid.js'
import {columns,columnRadius} from './bridge-columns.js'
import {terrainHeight} from './simulation.js'

// Match the .33 m Rapier capsule and .025 m controller offset, with a small
// allowance for rounding. Navigation cells alone only describe their centres.
const clearance=.37,reach=30
const sampleDirections=Array.from({length:8},(_,i)=>[Math.cos(i*Math.PI/4),Math.sin(i*Math.PI/4)])

// Horizontal strips let the parity test cast a complete eastward ray,
// including across courtyards. Pad every strip range for capsule contact.
const strip=y=>Math.floor(y/4)
const none=[]
function insert(bins,low,high,item){
  const end=strip(high)
  for(let i=strip(low);i<=end;i++){
    const bucket=bins.get(i)
    if(bucket)bucket.push(item)
    else bins.set(i,[item])
  }
}
function region(rings,radius){
  const bins=new Map()
  for(const p of rings){
    for(let i=2;i<p.length;i+=2){
      const ax=p[i-2],ay=p[i-1],bx=p[i],by=p[i+1]
      const low=Math.min(ay,by)-radius,high=Math.max(ay,by)+radius
      insert(bins,low,high,{ax,ay,bx,by,low,high})
    }
  }
  return (x,y)=>{
    let inside=false
    for(const {ax,ay,bx,by,low,high} of bins.get(strip(y))??none){
      if(y<low||y>high||x>Math.max(ax,bx)+radius)continue
      const dx=bx-ax,dy=by-ay
      if((ay>y)!==(by>y)&&x<ax+dx*(y-ay)/dy)inside=!inside
      if(x<Math.min(ax,bx)-radius)continue
      const u=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy||1)))
      if((x-ax-u*dx)**2+(y-ay-u*dy)**2<=radius*radius)return 0
    }
    return inside?1:-1
  }
}

export async function createLanding(map,ground,asset){
  const grid=await loadGrid(asset??(await import('virtual:gc-walk-grid')).default,map.bounds)
  const [west,south,east,north]=map.bounds,width=east-west
  const cost=(x,y)=>grid[(Math.floor(y)-south)*width+Math.floor(x)-west]
  // The last wall is the rectangular extraction boundary, not an obstacle.
  const wall=region(map.walls.slice(0,-1),clearance),river=region(map.channels,.5)
  const road=region(map.streets,.5),paving=region(map.paving,.45)
  // Keep clear of the bridge even if it has not finished loading yet.
  const circles=new Map()
  for(const [x,y,r] of [...map.poles,...columns.map(([x,y])=>[x,y,columnRadius])]){
    const limit=r+.08+clearance
    insert(circles,y-limit,y+limit,{x,y,squared:limit**2})
  }
  function safe(x,y){
    // A crossing can cost 1, just like a footway. Require physical pavement
    // clearance when the road polygon contains the sidewalk.
    const roadside=road(x,y)>=0
    if(roadside&&paving(x,y)!==1)return false
    if(river(x,y)>=0||wall(x,y)>=0)return false
    for(const p of circles.get(strip(y))??none){
      if((x-p.x)**2+(y-p.y)**2<p.squared)return false
    }
    const z=ground(x,y)
    if(!Number.isFinite(z))return false
    // Some RDL_SWAR_AS pavement polygons also cover a concrete median.
    // Its top is 45 mm above the local TIN, the sidewalk 4 mm below.
    if(roadside&&z>terrainHeight(map,x,y)+.02)return false
    for(const [u,v] of sampleDirections){
      const side=ground(x+.5*u,y+.5*v)
      if(!Number.isFinite(side)||Math.abs(side-z)>.15)return false
    }
    return true
  }
  // Validate the requested position before moving it to any grid centre.
  // Include adjacent forbidden cells even when only their corner is touched.
  function clearCells(x,y){
    for(let i=Math.floor(x-clearance);i<=Math.floor(x+clearance);i++){
      for(let j=Math.floor(y-clearance);j<=Math.floor(y+clearance);j++){
        if(Math.max(i-x,0,x-i-1)**2+Math.max(j-y,0,y-j-1)**2>clearance**2)continue
        if(i<west||i>=east||j<south||j>=north||!cost(i,j))return false
      }
    }
    return true
  }
  return (x,y,heading)=>{
    if(![x,y,heading].every(Number.isFinite)||x<west||x>=east||y<south||y>=north)return null
    const degrees=((heading%(2*Math.PI))*180/Math.PI+360)%360
    // Costs 1–3 identify paths/aprons/plazas, 4–6 designate other open
    // surfaces. Do not spawn inside a woodland proxy or a traffic lane.
    const here=cost(x,y)
    if(here>=1&&here<=6&&clearCells(x,y)&&safe(x,y))return [x,y,degrees]
    // Walk outwards without sorting a 30 m disc. Every cell beyond the
    // current square has distance >= r+.5, and every penalty is positive
    // or zero. Break score ties in the original south-to-north row order.
    const cx=Math.floor(x),cy=Math.floor(y)
    let best=Infinity,bx,by
    function consider(i,j){
      if(i<=west||i>=east-1||j<=south||j>=north-1)return
      const price=cost(i,j)
      if(!price||price>6)return
      const d=Math.hypot(i+.5-x,j+.5-y)
      if(d>reach)return
      const score=d+(price<=2?0:price===3?1:4)
      if(score>best||score===best&&(j>by||j===by&&i>=bx))return
      if(safe(i+.5,j+.5)){best=score;bx=i;by=j}
    }
    consider(cx,cy)
    for(let r=1;r<=reach&&r-.5<=best;r++){
      for(let i=cx-r;i<=cx+r;i++){consider(i,cy-r);consider(i,cy+r)}
      for(let j=cy-r+1;j<cy+r;j++){consider(cx-r,j);consider(cx+r,j)}
    }
    return best===Infinity?null:[bx+.5,by+.5,degrees]
  }
}
