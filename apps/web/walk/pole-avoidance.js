// The verified, metre-spaced shared grid is never edited. Test the whole
// square against the Rapier pole, pedestrian radius and controller gap;
// checking cell centres alone could let a smoothed line skim a corner.
export function avoidPoles(source,[west,south,east,north],poles=[]){
  const width=east-west,height=north-south
  if(source.length!==width*height||!Array.isArray(poles))throw Error('Invalid navigation grid or poles')
  if(!poles.length)return source
  // A Buffer.slice() would still alias the original grid in Node.
  const grid=new Uint8Array(source)
  for(const [eastM,northM,r] of poles){
    if(![eastM,northM,r].every(Number.isFinite)||r<=0)throw Error('Invalid pole position or radius')
    const x=eastM-west,y=northM-south
    const radius=r+.08+.33+.025+.001
    const minI=Math.max(0,Math.floor(x-radius)),maxI=Math.min(width-1,Math.floor(x+radius))
    const minJ=Math.max(0,Math.floor(y-radius)),maxJ=Math.min(height-1,Math.floor(y+radius))
    for(let j=minJ;j<=maxJ;j++)for(let i=minI;i<=maxI;i++){
      const dx=Math.max(0,Math.abs(i+.5-x)-.5)
      const dy=Math.max(0,Math.abs(j+.5-y)-.5)
      if(dx*dx+dy*dy<=radius*radius)grid[j*width+i]=0
    }
  }
  return grid
}
