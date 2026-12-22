import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { normalizePath } from 'vite'
import { packBinary } from './walk-grid-plugin.mjs'

const entry = new URL(import.meta.resolve('@dimforge/rapier2d-compat'))
const source = normalizePath(fileURLToPath(entry))
const binary = new URL('rapier_wasm2d_bg.wasm', entry)
const loader = normalizePath(fileURLToPath(new URL('./walk/grid.js', import.meta.url)))

// In the compat package init() passes the compiled bytes to wasm-bindgen's
// module_or_path. Match that one argument structurally, including every byte
// of the separate package WASM. Never guess a minified function name.
function argument(ast, raw) {
  const encoded = raw.toString('base64')
  const matches = []
  function visit(node) {
    if (!node || typeof node !== 'object') return
    if (node.type === 'Property' && node.key.name === 'module_or_path') {
      const member = node.value
      const call = member.object
      if (member.type === 'MemberExpression' && !member.computed && member.property.name === 'buffer'
          && call.type === 'CallExpression' && call.callee.type === 'MemberExpression'
          && !call.callee.computed && call.callee.property.name === 'toByteArray'
          && call.arguments.length === 1 && call.arguments[0].value === encoded)
        matches.push(member)
    }
    for (const child of Object.values(node)) visit(child)
  }
  visit(ast)
  if (matches.length !== 1) throw new Error('Expected one matching WASM initializer')
  return matches[0]
}

export function rapierPlugin() {
  let base
  return {
    name: 'gc-rapier-wasm',
    // Node tests and the Vite dev server keep the original offline package.
    apply: 'build',
    enforce: 'pre',
    configResolved(config) { base = config.base },
    transform(code, id) {
      if (normalizePath(id) !== source) return
      let replacement, asset
      try {
        const raw = readFileSync(binary)
        const { start, end } = argument(this.parse(code), raw)
        asset = packBinary(raw, 'rapier2d')
        const info = { ...asset.info, label: 'Rapier WASM', url: base + asset.file }
        // wasm-bindgen awaits module_or_path. Return the bounded Uint8Array,
        // not its backing buffer (the decoder reserves one extra byte).
        replacement = `import {loadBinary as __gcLoadRapier} from ${JSON.stringify(loader)};\n` +
          code.slice(0, start) + `__gcLoadRapier(${JSON.stringify(info)})` + code.slice(end)
        this.parse(replacement)
      } catch (error) {
        this.warn('Keeping the original inline Rapier initializer: ' + error.message)
        return
      }
      this.addWatchFile(fileURLToPath(binary))
      this.emitFile({ type: 'asset', fileName: asset.file, source: asset.bytes })
      return { code: replacement, map: null }
    },
  }
}
