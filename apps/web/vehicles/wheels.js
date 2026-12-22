// Metres in the actor frame (+Y up, +Z forward). Each wheel is built about
// its axle so that tyre, rotor, hub and spokes can share a single rotation.
const turn=2*Math.PI
const rubber=0x15181c,shoulder=0x24282d,sidewall=0x1e2024
const lip=0xd7dee3,barrel=0x30363c,disc=0x74797c,alloy=0xbfcad0
const cast=0x56616c,graphite=0x242d36

// Five swept spokes, five broad turbine blades, or five opposed pairs.
// Angles are local to each 72-degree sector, in radians.
const styles=[
  {rim:.684,spokes:[[-.25,.19,-.08,.188]],metal:alloy},
  {rim:.712,spokes:[[-.33,.21,.035,.427]],metal:0xe0e4e6},
  {rim:.738,spokes:[[-.247,-.032,-.213,-.102],[.032,.247,.102,.213]],metal:0xcbd2d8}
]

export function wheels({face,shell},kind,brand){
  const suv=kind===1,r=suv?.35:.318,w=suv?.9:.881
  const style=styles[brand],rim=style.rim-(suv?.022:0)
  // Reserve extra faces for the paired spokes. Multiples of four keep the
  // four tyre contact points exactly at local ground level.
  const segments=style.spokes.length===2?16:20
  for(const side of [-1,1])for(const axle of [-1.38,1.38]){
    // Flip both X and Z on the other side, preserving outward winding.
    const point=(inset,rad,a)=>[side*(w-inset),r+r*rad*Math.cos(a),axle+side*r*rad*Math.sin(a)]
    const ring=(inset,rad,n=segments)=>Array.from({length:n},(_,i)=>point(inset,rad,turn*i/n))

    // Closed lathed profile: inner shoulder to tread, outside bevel,
    // sidewall, polished lip and recessed wheel well.
    let prev=ring(suv?.234:.214,.918)
    face(rubber,[...prev].reverse())
    for(const [inset,rad,tint] of [
      [suv?.212:.192,1,shoulder],[.034,1,rubber],[.009,.932,shoulder],
      [.011,rim,sidewall],[.004,rim-.041,lip],[.038,rim-.067,barrel]
    ]){
      const next=ring(inset,rad)
      shell(tint,prev,next)
      prev=next
    }
    face(0x101419,prev)

    function solid(back,front,edge,finish){
      shell(edge,back,front)
      face(finish,front)
      face(edge,[...back].reverse())
    }
    solid(ring(.0378,rim*.736,12),ring(.029,rim*.724,12),cast,disc)
    for(let k=0;k<5;k++){
      const phase=k*turn/5
      for(const [a,b,c,d] of style.spokes){
        // A recessed outer seat follows the lip. The bright cut face
        // tapers back from the hub to reveal the brake disc between spokes.
        const blade=(inner,outer,bevel)=>[
          point(inner,.127,phase+a+bevel),point(outer,rim-.043,phase+c+bevel),
          point(outer,rim-.043,phase+d-bevel),point(inner,.127,phase+b-bevel)
        ]
        solid(blade(.022,.023,0),blade(.006,.011,.017),graphite,style.metal)
      }
    }
    solid(ring(.028,.173,8),ring(.003,.145,8),alloy,graphite)
  }
}
