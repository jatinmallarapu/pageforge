/** Credential-free, network-isolated Compose service consumes UUID-named browser jobs. */
import fs from 'node:fs/promises';
import path from 'node:path';
import { check } from './check.mjs';
import { chromium } from 'playwright';
const queue = process.env.PAGEFORGE_QUEUE || '/app/runtime/sandbox_queue';
await fs.mkdir(queue, { recursive: true });
const browser = await chromium.launch({headless:true,args:process.env.PF_CONTAINER ? ["--no-sandbox"] : []});
await fs.writeFile(path.join(queue, "READY"), JSON.stringify({chromium:browser.version(),node:process.version,platform:process.platform}));
for (;;) {
  if (await fs.stat(path.join(queue,"STOP")).catch(()=>null)) { await browser.close(); break; }
  for (const name of (await fs.readdir(queue)).filter(n => /^[a-f0-9-]{36}\.request\.json$/.test(n))) {
    const request = path.join(queue, name), output = request.replace('.request.json', '.result.json');
    try {
      const result = await check(JSON.parse(await fs.readFile(request, 'utf8')), browser);
      await fs.writeFile(output + '.tmp', JSON.stringify(result)); await fs.rename(output + '.tmp', output);
    } catch (error) { await fs.writeFile(output, JSON.stringify({ error: String(error.message) })); }
    await fs.unlink(request);
  }
  await new Promise(resolve => setTimeout(resolve, 250));
}
