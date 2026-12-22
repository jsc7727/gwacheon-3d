// Vite serves the original files directly during development. The build-only
// plugin replaces this module before the glob can emit duplicate assets.
const paths = import.meta.glob('../../packages/assets/dist/buildings/*.blend', {
  eager: true, import: 'default', query: '?url',
})
export default { raw: Object.fromEntries(Object.entries(paths).map(([path, url]) => [
  path.split('/').at(-1).slice(0, -6), url,
])) }
