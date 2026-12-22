// Stable wardrobe swatches in sRGB. The first three sets include the
// original E/F/G outfits. Keep the familiar distant crowd colours as well.
// Each row is a coordinated coat, trousers and accessory or stripe.
const wardrobe=[
  [ // Denim
    [0x8198bf,0x49454a,0xd3c4af],[0x4b596e,0xcabda2,0x945646],
    [0x517297,0x323843,0xf1e5c9],[0x49637e,0x967965,0xcdc8bd],
    [0x7b899c,0x333644,0x593e30],[0x376271,0xcec2aa,0xb75e45],
    [0x324e6b,0xb6af9d,0xf1dab3],[0x95aec0,0x545346,0xa65a32]
  ],
  [ // Cardigan
    [0xffcf70,0x91a8c7,0xccadd7],[0xb87373,0xf0e1c8,0x753e40],
    [0x95b4a2,0x46576a,0xdcc4aa],[0xc4accc,0x4b4946,0xe9d4ae],
    [0xe9d8bd,0x79594b,0x814641],[0x954c5d,0xd4c6b9,0xe7c770],
    [0xabbfdb,0x383c4b,0x9d6539],[0xd8a78e,0x4a5363,0x373849]
  ],
  [ // Rugby
    [0x354c42,0xc9af8d,0xf4e7ce],[0x283852,0xb4ac9d,0xede9db],
    [0x783d42,0x3b4250,0xede8da],[0x31535a,0xd7bc9b,0xc5d7cf],
    [0xc08b45,0x435468,0x343844],[0x626177,0xae9280,0xe9dfcd],
    [0x9d5f4f,0x425362,0xffebce],[0x345f89,0x3c342d,0xdde8ed]
  ],
  [ // Hoodies
    [0xbbc6ce,0x333644,0xc27152],[0x7c7861,0x302e2c,0xc8c3a8],
    [0x485d8a,0xb2b2ae,0x302d2c],[0x46665b,0xdcd6c9,0xb49576],
    [0x934840,0x4a5565,0xe3d7ba],[0x393b44,0x6f7883,0xcf9058],
    [0xc99d54,0x3a4251,0x5f4436],[0xb7a4ad,0x4e4758,0xf6eee3]
  ],
  [ // Trench coats
    [0xb9b4a6,0x323843,0x654536],[0x81695f,0x373c46,0xdfba8d],
    [0xb38b61,0x4a3935,0x643729],[0xd4c2a2,0x46576a,0x984743],
    [0x71806c,0x3f3730,0xab7845],[0x647389,0xd2c5ac,0x383130],
    [0x614842,0xccbba0,0x313843],[0x465264,0x898984,0xccae7c]
  ],
  [ // Suits
    [0x3d434c,0x333840,0x7b4248],[0x273a57,0x263549,0x9cb7d1],
    [0x515966,0x434c55,0x9e6070],[0x66534e,0x564840,0xd1b490],
    [0x353b48,0x2d323c,0x94adb0],[0x657480,0x46576a,0xdbd9d4],
    [0x474446,0x3d393f,0xad7c48],[0x354b4c,0x2f3a3a,0xceb895]
  ]
]
const hairTones=[0x201c1b,0x282123,0x332422,0x49332b,0x372d29,0x242329,
  0x322925,0x47342e,0x5e443a,0x4c3126,0x32211e,0x766e68,0x876047,0x353132]
const complexion=[0xc98f73,0xf3bc94,0xe6b18d,0xeab89a,0xdb9c7a,0xf1c1a0,0xeeb49c,0xd8a081]
const strides=[1,2,4,5,7,8]
const cache=new Map()

// Odd multipliers and xorshifts are a 32-bit permutation: no collisions
// between route/slot keys, and no state dependent on camera order.
function mix(n){
  n=Math.imul(n^(n>>>16),0x7feb352d)
  n=Math.imul(n^(n>>>15),0x846ca68b)
  return (n^(n>>>16))>>>0
}

export function profile(routeIndex,slot){
  if(!Number.isInteger(routeIndex)||!Number.isInteger(slot)||routeIndex<0||slot<0||
     routeIndex>65535||slot>65535)throw new RangeError('Expected unsigned 16-bit route and slot')
  const key=routeIndex*65536+slot
  if(cache.has(key))return cache.get(key)
  // Prime-to-period strides separate adjacent walkers on one path. The two
  // phase offsets were screened against the actual simultaneous encounters.
  const selection=mix(routeIndex+93799),cut=mix(routeIndex+47287)
  const style=(selection%6+slot*(selection&16?1:5))%6
  const hair=((cut>>>8)%9+slot*strides[(cut>>>16)%6])%9
  const id=mix(key^0xc3d7f961)
  const dye=mix(id^0x85536311),fit=mix(id^0x76a7c415)
  const face=[1,3,4,6].includes(hair)?'F':(fit&1?'E':'G')
  const scale=.90+.12*((fit>>>16)+(dye>>>16))/131070
  const [coat,pants,accent]=wardrobe[style][(id>>>21)%wardrobe[style].length]
  const result=Object.freeze({style,hair,face,scale,seed:id/4294967296,coat,pants,accent,
    hairColor:hairTones[dye%hairTones.length],skin:complexion[(fit>>>3)%complexion.length]})
  cache.set(key,result)
  return result
}
