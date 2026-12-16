import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

export const sbomSources = Object.freeze({
  'sbom-frontend.md': 'frontend/sbom.md',
  'sbom-documentation-portal.md': 'documentation_portal/sbom.md',
  'sbom-api.md': 'api/sbom.md',
  'sbom-import_sponsor_data.md': 'import_sponsor_data/sbom.md',
  'sbom-import_standards.md': 'import_standards/sbom.md',
  'sbom-db.md': 'db/sbom.md',
  'sbom-export.md': 'export/sbom.md',
})

export function sbomAssetsPlugin({
  sourceRoot = process.env.SBOM_SOURCE_ROOT ||
    fileURLToPath(new URL('../../', import.meta.url)),
} = {}) {
  const root = resolve(sourceRoot)
  const sources = Object.entries(sbomSources).map(
    ([fileName, relativePath]) => ({
      fileName,
      sourcePath: resolve(root, relativePath),
    })
  )

  async function readSource({ fileName, sourcePath }) {
    try {
      return await readFile(sourcePath)
    } catch (error) {
      throw new Error(
        `[sbom-assets] Cannot read ${fileName} from ${sourcePath}: ${error.message}`,
        { cause: error }
      )
    }
  }

  function readSources() {
    return Promise.all(
      sources.map(async (source) => ({
        fileName: source.fileName,
        contents: await readSource(source),
      }))
    )
  }

  return {
    name: 'studybuilder:sbom-assets',
    async configureServer(server) {
      await readSources()
      const routes = new Map(
        sources.map((source) => [
          `${server.config.base}${source.fileName}`,
          source,
        ])
      )
      server.middlewares.use(async (request, response, next) => {
        const source = routes.get(request.url?.split('?')[0])
        if (!source || !['GET', 'HEAD'].includes(request.method)) return next()

        try {
          const contents = await readSource(source)
          response.statusCode = 200
          response.setHeader('Content-Type', 'text/markdown; charset=utf-8')
          response.setHeader('Cache-Control', 'no-store')
          response.setHeader('Content-Length', String(contents.byteLength))
          response.end(request.method === 'HEAD' ? undefined : contents)
        } catch (error) {
          next(error)
        }
      })
    },
    async buildStart() {
      const watchFiles = new Set(sources.map((source) => source.sourcePath))
      for (const sourcePath of watchFiles) this.addWatchFile(sourcePath)
      await readSources()
    },
    async generateBundle() {
      for (const { fileName, contents } of await readSources()) {
        this.emitFile({ type: 'asset', fileName, source: contents })
      }
    },
  }
}
