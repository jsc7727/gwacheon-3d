// Per-component deltas, low bytes together then high bytes together. Work
// on the integer bit patterns so float32 coordinates round-trip exactly.
export function encode(values, components) {
  const bytes = new Uint8Array(values.byteLength)
  const width = values.BYTES_PER_ELEMENT
  const n = values.length / components
  for (let c=0; c<components; c++) {
    let prev=0
    for (let i=0; i<n; i++) {
      const value=values[i*components+c], delta=value-prev
      for(let j=0;j<width;j++)bytes[(c*width+j)*n+i]=delta>>>(8*j)
      prev=value
    }
  }
  return bytes
}

export function decode(bytes, offset, count, width, components) {
  const values = width===4?new Uint32Array(count*components):new Uint16Array(count*components)
  for(let c=0; c<components; c++) {
    let prev=0
    for(let i=0;i<count;i++) {
      let delta=0
      for(let j=0;j<width;j++)delta|=bytes[offset+(c*width+j)*count+i]<<(8*j)
      prev=(prev+delta)>>>0
      values[i*components+c]=prev
    }
  }
  return values
}
