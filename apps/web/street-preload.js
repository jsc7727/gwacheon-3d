// Each task shares its in-flight promise with an arriving gesture. A failed
// background request is retried on demand without rebuilding its siblings.
export function sharedTask(work){
  let task
  return ()=>task??=Promise.resolve().then(work).catch(error=>{
    task=undefined
    throw error
  })
}

export function streetLoader(open){
  const get=sharedTask(open)
  let idle,loading=false,prepared=false,failedAt=-Infinity
  function preload(){
    if(loading||prepared||performance.now()-failedAt<10000)return
    loading=true
    get().then(session=>session.preload()).then(()=>{prepared=true},()=>{
      failedAt=performance.now()
    }).finally(()=>{loading=false})
  }
  function schedule(available){
    clearTimeout(idle)
    // Never compete with the initial map, a deep link or a metered session.
    const connection=navigator.connection
    if(connection?.saveData||/2g/.test(connection?.effectiveType)||navigator.deviceMemory<=2)return
    idle=setTimeout(()=>{
      const run=()=>{if(!document.hidden&&available())preload()}
      if(window.requestIdleCallback)window.requestIdleCallback(run,{timeout:1800})
      else run()
    },850)
  }
  async function enter(){
    clearTimeout(idle)
    const background=loading
    try{return await (await get()).enter()}
    catch(error){
      // A speculative fetch might have failed just as the user zoomed.
      // Retry only the missing task once, using the same successfully built resources.
      if(!background)throw error
      return (await get()).enter()
    }
  }
  return {schedule,preload,enter}
}
