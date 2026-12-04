import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as esbuild from 'esbuild';

const __dirname = dirname(fileURLToPath(import.meta.url));
const css = readFileSync(join(__dirname, 'src', 'styles.css'), 'utf8');
const args = process.argv.slice(2);
if (args.length && (args.length !== 3 || args[0] !== '--snapshot')) {
  throw new Error('Usage: node ui/build.mjs [--snapshot INPUT.json OUTPUT.html]');
}
let snapshotTag = '';
if (args.length) {
  const snapshot = JSON.parse(readFileSync(args[1], 'utf8'));
  if (!snapshot?.project?.title) throw new Error('Snapshot must include project.title');
  const json = JSON.stringify(snapshot).replaceAll('<', '\\u003c');
  snapshotTag = `<script type="application/json" id="pulse-snapshot">${json}</script>`;
}


const built = await esbuild.build({
  entryPoints: [join(__dirname, 'src', 'app.js')],
  bundle: true,
  format: 'esm',
  minify: true,
  write: false,
  target: ['es2022'],
});

const js = built.outputFiles[0].text.replace(/<\/script>/gi, '<\\/script>');

const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Pulse</title>
  <style>${css}</style>
</head>
<body>
  <div id="root"></div>
  ${snapshotTag}
  <script type="module">${js}</script>
</body>
</html>
`;

const outPath = args[2] || join(__dirname, 'dist', 'monitor.html');
mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath, html, 'utf8');
console.log(`Built ${outPath} (${html.length} bytes)`);
