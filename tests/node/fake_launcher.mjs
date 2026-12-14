// A stand-in for BlueForce's launcher in athena_start.test.mjs (D182). It starts ATHENA as BlueForce's launcher will,
// with stopOnExit, writes what happened to a report file, then ends as the test asks: "exit" ends it at once (its exit
// handlers run), "wait" waits to be stopped by a signal or killed outright.
//
//     node fake_launcher.mjs '<startAthena options as JSON>' <report file> exit|wait
import fs from 'node:fs';
import { startAthena, stopOnExit } from '../../blueforce/athena_start.mjs';

const [options, report, how] = process.argv.slice(2);
const athena = await startAthena(JSON.parse(options));
stopOnExit(athena);
fs.writeFileSync(report, JSON.stringify({ state: athena.state, reason: athena.reason, health: athena.health,
  launcher: process.pid }));
if (how === 'exit') process.exit(0);
setInterval(() => {}, 60000);
