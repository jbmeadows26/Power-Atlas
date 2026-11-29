import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const repository = fileURLToPath(new URL('../..', import.meta.url));
const sourceCommit = (process.env.EA_BACKEND_SOURCE_COMMIT || execFileSync(
  'git', ['rev-parse', 'HEAD'], { cwd: repository, encoding: 'utf8' },
)).trim();
if (!/^[0-9a-f]{40}$/.test(sourceCommit)) throw new Error('A full source commit SHA is required.');
execFileSync('git', ['cat-file', '-e', `${sourceCommit}^{commit}`], { cwd: repository });
const headCommit = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: repository, encoding: 'utf8' }).trim();
if (sourceCommit !== headCommit) throw new Error('Backend source identity must equal the checked-out commit.');
const dirty = execFileSync('git', ['status', '--porcelain', '--',
  'eastern-axis/backend', 'eastern-axis/server', 'eastern-axis/scripts/build-neon.mjs',
  'eastern-axis/package.json', 'eastern-axis/package-lock.json'], { cwd: repository, encoding: 'utf8' }).trim();
if (dirty) throw new Error('Backend source tree is not clean; refusing to emit a misleading identity.');

await mkdir('neon-release', { recursive: true });
await build({
  entryPoints: ['server/neon-function.ts'],
  outfile: 'neon-release/index.mjs',
  bundle: true,
  platform: 'node',
  format: 'esm',
  target: 'node24',
  packages: 'bundle',
  minify: false,
  sourcemap: false,
  logLevel: 'info',
  define: {
    __EA_BACKEND_SOURCE_COMMIT__: JSON.stringify(sourceCommit),
  },
});

const bundle = await readFile('neon-release/index.mjs');
const manifest = {
  schema: 'eastern-axis.neon-backend-release.v1',
  sourceCommit,
  entrypoint: 'eastern-axis/server/neon-function.ts',
  runtime: 'nodejs24',
  bundle: {
    path: 'index.mjs',
    bytes: bundle.length,
    sha256: createHash('sha256').update(bundle).digest('hex'),
  },
};
await writeFile('neon-release/release-manifest.json', JSON.stringify(manifest, null, 2) + '\n');
