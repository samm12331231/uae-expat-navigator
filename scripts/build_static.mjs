import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';

const frontend = new URL('../frontend/', import.meta.url);
const output = new URL('../static-dist/', import.meta.url);
await mkdir(output, { recursive: true });
for (const filename of ['app.js', 'style.css']) {
  await copyFile(new URL(filename, frontend), new URL(filename, output));
}
const html = await readFile(new URL('index.html', frontend), 'utf8');
const backend = 'https://uae-expat-navigator.onrender.com';
const meta = [
  `<meta name="navigator-api" content="${backend}/">`,
  `<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src ${backend}; img-src 'self' data:; media-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'">`,
].join('\n');
await writeFile(new URL('index.html', output), html.replace('<head>', '<head>\n' + meta));
