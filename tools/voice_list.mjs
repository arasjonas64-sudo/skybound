// lists every sentence the tower can say: node --import ./test/hook.mjs tools/voice_list.mjs out.json
import fs from 'fs'; import { SAY, welcome, ahead } from '../js/game/flight.js'; import { AIRPORTS } from '../js/core/geo.js';
const L = [...Object.values(SAY).flat(), ...Object.values(AIRPORTS).flatMap(a => [welcome(a.city), ahead(a.city)])]; fs.writeFileSync(process.argv[2], JSON.stringify({ twr: L })); console.log(L.length, 'sentences');
