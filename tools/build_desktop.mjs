// node tools/build_desktop.mjs <unpacked electron dir> <out dir>: game + desktop shell inside an Electron folder
import fs from 'fs'; import path from 'path'; const [, , el, out] = process.argv;
fs.rmSync(out, { recursive: true, force: true }); fs.cpSync(el, out, { recursive: true }); fs.rmSync(out + '/resources/default_app.asar', { force: true });
const a = out + '/resources/app'; fs.cpSync('desktop', a, { recursive: true });
for (const f of ['index.html', 'css', 'js', 'assets', 'vendor', 'CREDITS.md', 'LICENSE.txt']) fs.cpSync(f, a + '/game/' + f, { recursive: true });
fs.cpSync('tools', a + '/tools', { recursive: true }); fs.copyFileSync('CREDITS.md', out + '/CREDITS.md'); fs.copyFileSync('LICENSE.txt', out + '/LICENSE-Skybound.txt');
const L = out + '/locales'; for (const f of fs.readdirSync(L)) if (f !== 'en-US.pak' && f !== 'en-GB.pak') fs.rmSync(path.join(L, f));
console.log('built', out);
