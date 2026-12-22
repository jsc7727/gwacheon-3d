import {sharedTask} from '../street-preload.js'

// Lightweight queue for independent preparation work. Yield between CPU
// batches on the map. An actual request can claim the pending job at once.
export function preparation(){
  let urgent=false,deadline=0
  const waiting=new Set()
  function pause(){
    if(urgent){
      // A gesture may arrive before the idle scans finish. Keep the
      // remaining work responsive even after promotion; awaiting undefined
      // repeatedly only drains microtasks and does not let the map paint.
      if(performance.now()<deadline)return
      deadline=performance.now()+6
      return globalThis.scheduler?.yield?.()??new Promise(resolve=>setTimeout(resolve,0))
    }
    return new Promise(resolve=>{
      let handle
      const idle=typeof requestIdleCallback==='function'
      function release(){
        waiting.delete(release)
        if(idle)cancelIdleCallback(handle)
        else clearTimeout(handle)
        resolve()
      }
      waiting.add(release)
      handle=idle?requestIdleCallback(release,{timeout:200}):setTimeout(release,16)
    })
  }
  function promote(){
    urgent=true
    deadline=performance.now()+6
    for(const run of waiting)run()
  }
  const stage=work=>sharedTask(async()=>{await pause();return work()})
  return {pause,promote,stage}
}
