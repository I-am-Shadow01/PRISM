// web/ is the single source for the stylesheet, the dropdown rules, the language dictionary and the
// pre-paint script. This copies them into the Next app so a change is made once. Runs before dev and build.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, '../../web');
const app = resolve(here, '..');
const read = (p) => readFileSync(resolve(web, p), 'utf8').replace(/\r\n/g, '\n');
const write = (p, s) => { mkdirSync(dirname(resolve(app, p)), { recursive: true }); writeFileSync(resolve(app, p), s); };

const style = read('style.css');
const dropdown = read('dropdown.css');

// The pages in public/ (study, research study) load these as plain files.
write('public/style.css', style);
write('public/dropdown.css', dropdown);
write('public/prefs.js', read('prefs.js'));
for (const f of ['study.html', 'study.js', 'research-study.html', 'research-study.js']) write('public/' + f, read(f));
write('app/ui/dropdown.css', dropdown);

// The app's own stylesheet: dropdown.css is imported by the components, fonts sit beside it,
// and the card entrance is keyed to the wrapper the React app swaps on a choice.
const globals = style
  .replace('@import url("dropdown.css");\n\n', '')
  .replaceAll('url("fonts/', 'url("./fonts/')
  .replaceAll('.event.enter', '.enter-on > .event')
  + '\n/* Shown only while mock data is on (lib/config.ts) */\n#mock-note { padding: var(--space-sm) var(--space-md); color: var(--color-warn); background: var(--color-warn-bg); border-left: 2px solid var(--color-warn); border-radius: var(--radius-control); font-weight: 500; }\n';
write('app/globals.css', globals);

// dict.js is `window.PRISM_DICT = {...};` and the object is plain JSON.
const raw = read('dict.js');
const json = raw.slice(raw.indexOf('{'), raw.lastIndexOf('}') + 1);
write('lib/dict.json', JSON.stringify(JSON.parse(json), null, 1) + '\n');
console.log('synced web/ -> web-next');
