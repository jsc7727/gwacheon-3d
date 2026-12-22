// Illustrative, metre-scale textile presets, not measured garments.
// Areal mass kg/m², friction coefficient, bend/stretch compliance m/N,
// damping s⁻¹, thickness and maximum free displacement in metres.
const fabric=(name,density,friction,bend,stretch,damping,thickness,tether)=>
  Object.freeze({name,density,friction,bend,stretch,damping,thickness,tether})
export const textiles={
  denim:fabric('데님',.38,.55,.007,.00008,6,.0025,.028),
  knit:fabric('니트',.28,.65,.023,.00032,5,.0030,.036),
  cotton:fabric('면',.19,.42,.018,.00016,4,.0020,.034),
  twill:fabric('트윌',.25,.49,.012,.00011,5,.0022,.030)
}
export const wardrobe={
  E:{top:textiles.denim,pants:textiles.twill},
  F:{top:textiles.knit,pants:textiles.denim},
  G:{top:textiles.cotton,pants:textiles.twill}
}
