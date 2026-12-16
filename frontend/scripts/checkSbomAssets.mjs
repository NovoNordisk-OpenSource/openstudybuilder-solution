import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { sbomSources } from './sbomAssets.mjs'

const sourceRoot = resolve(
  process.env.SBOM_SOURCE_ROOT ||
    fileURLToPath(new URL('../../', import.meta.url))
)
const outputDir = resolve(
  process.argv[2] || fileURLToPath(new URL('../dist', import.meta.url))
)

for (const [fileName, relativePath] of Object.entries(sbomSources)) {
  const source = await readFile(resolve(sourceRoot, relativePath))
  const asset = await readFile(resolve(outputDir, fileName))
  if (!asset.equals(source)) {
    throw new Error(`[sbom-assets] ${fileName} differs from ${relativePath}`)
  }
}

console.log(
  `Verified ${Object.keys(sbomSources).length} canonical SBOM assets.`
)
