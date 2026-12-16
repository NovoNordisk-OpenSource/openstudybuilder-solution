import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { once } from 'node:events'
import {
  mkdir,
  mkdtemp,
  readFile,
  rm,
  unlink,
  writeFile,
} from 'node:fs/promises'
import { createServer as createHttpServer, request } from 'node:http'
import { tmpdir } from 'node:os'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { build, createServer } from 'vite'

import { sbomAssetsPlugin, sbomSources } from '../../scripts/sbomAssets.mjs'

const expectedSources = sbomSources

function sbomFileName(sourcePath) {
  const entry = Object.entries(sbomSources).find(
    ([, canonicalPath]) => canonicalPath === sourcePath
  )
  assert.ok(entry, `No SBOM mapping for ${sourcePath}`)
  return entry[0]
}

const licenseBytes = Buffer.concat([
  Buffer.from([0xef, 0xbb, 0xbf]),
  Buffer.from(
    '# Licenses\r\nCopyright \u00a9 Zo\u00eb\r\nCaf\u00e9 license\r\n'
  ),
])

async function createFixture(context, { omitSource } = {}) {
  const sourceRoot = await mkdtemp(join(tmpdir(), 'sbom-assets-'))
  context.after(() => rm(sourceRoot, { recursive: true, force: true }))
  const projectRoot = join(sourceRoot, 'project')
  await mkdir(projectRoot)
  await writeFile(
    join(projectRoot, 'index.html'),
    '<!doctype html><html><head><title>SBOM</title></head><body>SBOM</body></html>'
  )

  const contents = new Map()
  for (const sourcePath of new Set(Object.values(expectedSources))) {
    const bytes = Buffer.concat([
      licenseBytes,
      Buffer.from(`Source: ${sourcePath}\r\n`),
    ])
    contents.set(sourcePath, bytes)
    if (sourcePath === omitSource) continue
    const filePath = resolve(sourceRoot, sourcePath)
    await mkdir(dirname(filePath), { recursive: true })
    await writeFile(filePath, bytes)
  }
  return { sourceRoot, projectRoot, contents }
}

function viteConfig(fixture) {
  return {
    configFile: false,
    envFile: false,
    root: fixture.projectRoot,
    publicDir: false,
    logLevel: 'silent',
    plugins: [sbomAssetsPlugin({ sourceRoot: fixture.sourceRoot })],
    server: { middlewareMode: true, hmr: false, watch: null, cors: false },
    optimizeDeps: { noDiscovery: true, include: [] },
  }
}

async function startDevServer(context, fixture, base = '/') {
  const config = viteConfig(fixture)
  config.base = base
  config.plugins.push({
    name: 'test:sbom-fallthrough',
    configureServer(server) {
      server.middlewares.use((error, _request, response, _next) => {
        response.statusCode = 500
        response.end(error.message)
      })
      server.middlewares.use((_request, response) => {
        response.statusCode = 418
        response.setHeader('X-SBOM-Fallthrough', 'true')
        response.end('fallthrough')
      })
    },
  })
  const server = await createServer(config)
  context.after(() => server.close())
  const httpServer = createHttpServer(server.middlewares)
  httpServer.listen(0, '127.0.0.1')
  context.after(async () => {
    const closed = once(httpServer, 'close')
    httpServer.close()
    await closed
  })
  await once(httpServer, 'listening')
  return httpServer
}

function fetchAsset(server, path, method = 'GET') {
  return new Promise((resolveRequest, reject) => {
    const outgoing = request(
      {
        host: '127.0.0.1',
        port: server.address().port,
        path,
        method,
      },
      (response) => {
        const chunks = []
        response.on('data', (chunk) => chunks.push(chunk))
        response.on('error', reject)
        response.on('end', () =>
          resolveRequest({
            status: response.statusCode,
            headers: response.headers,
            body: Buffer.concat(chunks),
          })
        )
      }
    )
    outgoing.on('error', reject)
    outgoing.setTimeout(5000, () =>
      outgoing.destroy(new Error(`Timed out requesting ${method} ${path}`))
    )
    outgoing.end()
  })
}

test('maps all supported public SBOM names', () => {
  for (const fileName of [
    'sbom-frontend.md',
    'sbom-documentation-portal.md',
    'sbom-api.md',
    'sbom-import_sponsor_data.md',
    'sbom-import_standards.md',
    'sbom-db.md',
    'sbom-export.md',
  ]) {
    assert.ok(Object.hasOwn(sbomSources, fileName), fileName)
  }
  assert.equal(sbomSources['sbom-frontend.md'], 'frontend/sbom.md')
  assert.equal(
    sbomSources['sbom-import_sponsor_data.md'],
    'import_sponsor_data/sbom.md'
  )
})

test('emits exact SBOM bytes in production, dev, staging, and demo builds', async (context) => {
  const fixture = await createFixture(context)
  for (const mode of ['production', 'dev', 'staging', 'demo']) {
    const outDir = join(fixture.projectRoot, `dist-${mode}`)
    const result = await build({
      ...viteConfig(fixture),
      mode,
      build: { outDir, minify: false },
    })
    const assets = result.output.filter((output) =>
      output.fileName.startsWith('sbom-')
    )
    assert.deepEqual(
      assets.map((asset) => asset.fileName).sort(),
      Object.keys(expectedSources).sort()
    )
    for (const asset of assets) {
      assert.equal(asset.type, 'asset')
      const expected = fixture.contents.get(expectedSources[asset.fileName])
      assert.deepEqual(Buffer.from(asset.source), expected)
      assert.deepEqual(await readFile(join(outDir, asset.fileName)), expected)
    }
  }
})

test('serves mapped GET and HEAD requests with queries under the dev base', async (context) => {
  const fixture = await createFixture(context)
  const server = await startDevServer(context, fixture, '/studybuilder/')
  for (const [fileName, sourcePath] of Object.entries(expectedSources)) {
    const expected = fixture.contents.get(sourcePath)
    for (const method of ['GET', 'HEAD']) {
      const response = await fetchAsset(
        server,
        `/studybuilder/${fileName}?t=12345`,
        method
      )
      assert.equal(response.status, 200)
      assert.equal(
        response.headers['content-type'],
        'text/markdown; charset=utf-8'
      )
      assert.equal(response.headers['cache-control'], 'no-store')
      assert.equal(response.headers['content-length'], String(expected.length))
      assert.deepEqual(
        response.body,
        method === 'HEAD' ? Buffer.alloc(0) : expected
      )
    }
  }
  const unprefixed = await fetchAsset(
    server,
    `/${sbomFileName('frontend/sbom.md')}`
  )
  assert.equal(unprefixed.headers['x-sbom-fallthrough'], 'true')
})

test('rereads the canonical sponsor source on requests', async (context) => {
  const fixture = await createFixture(context)
  const server = await startDevServer(context, fixture)
  const fileName = sbomFileName('import_sponsor_data/sbom.md')
  const response = await fetchAsset(server, `/${fileName}?t=1`)
  assert.equal(response.status, 200)
  assert.deepEqual(
    response.body,
    fixture.contents.get('import_sponsor_data/sbom.md')
  )
  const updated = Buffer.concat([licenseBytes, Buffer.from('Updated\r\n')])
  await writeFile(
    resolve(fixture.sourceRoot, 'import_sponsor_data/sbom.md'),
    updated
  )
  const refreshed = await fetchAsset(server, `/${fileName}?t=2`)
  assert.equal(refreshed.status, 200)
  assert.deepEqual(refreshed.body, updated)
  assert.equal(refreshed.headers['content-length'], String(updated.length))
})

test('falls through for unknown paths, traversal paths, and non-GET/HEAD methods', async (context) => {
  const fixture = await createFixture(context)
  const server = await startDevServer(context, fixture)
  for (const path of [
    '/sbom-unknown.md',
    '/api/sbom.md',
    '/__proto__',
    `/${sbomFileName('frontend/sbom.md')}/../api/sbom.md`,
    '/%2e%2e/api/sbom.md',
  ]) {
    const response = await fetchAsset(server, path)
    assert.equal(response.status, 418)
    assert.equal(response.headers['x-sbom-fallthrough'], 'true')
    assert.equal(response.body.toString(), 'fallthrough')
  }
  for (const method of ['POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS']) {
    const response = await fetchAsset(
      server,
      `/${sbomFileName('frontend/sbom.md')}?t=1`,
      method
    )
    assert.equal(response.status, 418)
    assert.equal(response.headers['x-sbom-fallthrough'], 'true')
  }
})

test('fails at dev startup and build when a canonical source is missing', async (context) => {
  const fileName = sbomFileName('export/sbom.md')
  const missingSource = sbomSources[fileName]
  const fixture = await createFixture(context, { omitSource: missingSource })
  const checkError = (error) => {
    assert.ok(error.message.includes(fileName))
    assert.ok(
      error.message.includes(resolve(fixture.sourceRoot, missingSource))
    )
    return true
  }
  await assert.rejects(async () => {
    const server = await createServer(viteConfig(fixture))
    await server.close()
  }, checkError)
  await assert.rejects(
    () => build({ ...viteConfig(fixture), build: { write: false } }),
    checkError
  )
})

test('reports a read error when a dev source disappears after startup', async (context) => {
  const fixture = await createFixture(context)
  const server = await startDevServer(context, fixture)
  const sourcePath = resolve(fixture.sourceRoot, 'frontend/sbom.md')
  await unlink(sourcePath)
  const fileName = sbomFileName('frontend/sbom.md')
  const response = await fetchAsset(server, `/${fileName}?t=1`)
  assert.equal(response.status, 500)
  assert.ok(response.body.toString().includes(fileName))
  assert.ok(response.body.toString().includes(sourcePath))
})

test('watches canonical files once and retains the cause of source read errors', async (context) => {
  const fixture = await createFixture(context)
  const plugin = sbomAssetsPlugin({ sourceRoot: fixture.sourceRoot })
  const watched = []
  const buildContext = {
    addWatchFile: (sourcePath) => watched.push(sourcePath),
  }
  await plugin.buildStart.call(buildContext)
  assert.deepEqual(
    watched,
    [...new Set(Object.values(expectedSources))].map((sourcePath) =>
      resolve(fixture.sourceRoot, sourcePath)
    )
  )

  const sourcePath = resolve(fixture.sourceRoot, 'api/sbom.md')
  await unlink(sourcePath)
  const checkError = (error) => {
    assert.ok(error.message.includes(sbomFileName('api/sbom.md')))
    assert.ok(error.message.includes(sourcePath))
    assert.equal(error.cause.code, 'ENOENT')
    return true
  }
  await assert.rejects(() => plugin.buildStart.call(buildContext), checkError)
  await assert.rejects(
    () =>
      plugin.generateBundle.call({
        emitFile() {
          assert.fail('Missing sources must fail before emitting assets')
        },
      }),
    checkError
  )
})

test('normalizes relative source-root options and environment overrides', async (context) => {
  const fixture = await createFixture(context)
  const sourceRoot = relative(process.cwd(), fixture.sourceRoot)
  const previous = process.env.SBOM_SOURCE_ROOT
  let plugins
  try {
    process.env.SBOM_SOURCE_ROOT = sourceRoot
    const environmentPlugin = sbomAssetsPlugin()
    process.env.SBOM_SOURCE_ROOT = join(fixture.sourceRoot, 'missing')
    plugins = [environmentPlugin, sbomAssetsPlugin({ sourceRoot })]
  } finally {
    if (previous === undefined) delete process.env.SBOM_SOURCE_ROOT
    else process.env.SBOM_SOURCE_ROOT = previous
  }
  for (const plugin of plugins) {
    const watched = []
    await plugin.buildStart.call({
      addWatchFile: (sourcePath) => watched.push(sourcePath),
    })
    assert.deepEqual(
      watched,
      [...new Set(Object.values(expectedSources))].map((sourcePath) =>
        resolve(fixture.sourceRoot, sourcePath)
      )
    )
  }
})

test('verification command rejects changed and missing built assets', async (context) => {
  const fixture = await createFixture(context)
  const outputDir = join(fixture.projectRoot, 'dist')
  await mkdir(outputDir)
  for (const [fileName, sourcePath] of Object.entries(expectedSources)) {
    await writeFile(join(outputDir, fileName), fixture.contents.get(sourcePath))
  }
  const checkScript = fileURLToPath(
    new URL('../../scripts/checkSbomAssets.mjs', import.meta.url)
  )
  const check = () =>
    execFileSync(process.execPath, [checkScript, outputDir], {
      env: { ...process.env, SBOM_SOURCE_ROOT: fixture.sourceRoot },
      encoding: 'utf8',
      stdio: 'pipe',
    })
  assert.ok(
    check().includes(
      `Verified ${Object.keys(sbomSources).length} canonical SBOM assets`
    )
  )
  const fileName = sbomFileName('frontend/sbom.md')
  const assetPath = join(outputDir, fileName)
  await writeFile(assetPath, 'Outdated snapshot')
  assert.throws(check, (error) => {
    assert.ok(
      error.stderr.includes(`${fileName} differs from frontend/sbom.md`)
    )
    return true
  })
  await unlink(assetPath)
  assert.throws(check, (error) => {
    assert.match(error.stderr, /ENOENT/)
    return true
  })
})
