import {smoothRoute} from './sightline.js'
import {loadGrid} from './grid.js'
import {createRouter} from './route.js'
import {roadSpans} from './road-spans.js'
import {avoidPoles} from './pole-avoidance.js'
let ready,layout
self.onmessage=async event=>{
  const {start,goal,bounds,id,gridAsset,extraPoles=[]}=event.data
  try{
    const key=JSON.stringify([gridAsset.sha256,bounds,extraPoles])
    if(layout!==key){layout=key;ready=null}
    ready??=loadGrid(gridAsset,bounds).then(source=>{
      const grid=avoidPoles(source,bounds,extraPoles)
      const search=createRouter(grid,bounds)
      return (a,b)=>{
        const points=smoothRoute(search(a,b,{allCells:true}),grid,bounds)
        return {points,roads:roadSpans(points,grid,bounds)}
      }
    })
    const route=await ready
    self.postMessage({id,...route(start,goal)})
  }catch(error){
    ready=null
    self.postMessage({id,error:String(error)})
  }
}
