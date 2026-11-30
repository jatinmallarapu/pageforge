/** JSON stdin/stdout keeps model text out of shell command interpolation. */
import { applyPatches } from './ast.mjs';
let input = '';
for await (const part of process.stdin) input += part;
try { const data = JSON.parse(input); console.log(JSON.stringify(applyPatches(data.source, data.patches, data.expectedHash))); }
catch (error) { console.error(error.message); process.exitCode = 1; }
