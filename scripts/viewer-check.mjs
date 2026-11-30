/** Test the workbench itself at real viewport sizes, separately from generated-page checks. */
import { chromium } from 'playwright';
import fs from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
const browser = await chromium.launch({headless:true});
const axe = await fs.readFile(new URL('../node_modules/axe-core/axe.min.js',import.meta.url),'utf8');
const results = [];
await fs.mkdir(new URL('../runtime/viewer-evidence/',import.meta.url),{recursive:true});
try {
  for (const width of [390,768,1440]) {
    const page=await browser.newPage({viewport:{width,height:1000}});
    await page.goto(process.env.VIEWER_URL || 'http://127.0.0.1:3000',{waitUntil:'networkidle'});
    await page.locator('.status-label.passed').waitFor({timeout:30000});
    await page.getByRole('button',{name:new RegExp(width===390?'Mobile':width===768?'Tablet':'Desktop','i')}).click();
    await page.waitForFunction(()=>{
      const image=document.querySelector('.image-stack img');
      return image?.complete && image.naturalWidth>0;
    });
    await page.addScriptTag({content:axe});
    const result=await page.evaluate(async()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,style_loaded:getComputedStyle(document.querySelector('.shell')).display==='flex',
      violations:(await window.axe.run()).violations.filter(x=>['serious','critical'].includes(x.impact)).map(x=>({id:x.id,nodes:x.nodes.map(n=>({selector:n.target,reason:n.failureSummary}))}))}));
    results.push(result);
    await page.screenshot({path:fileURLToPath(new URL(`../runtime/viewer-evidence/${width}.png`,import.meta.url)),fullPage:true});
    await page.close();
  }
  console.log(JSON.stringify(results.map(x=>({width:x.width,scroll:x.scroll,violations:x.violations.map(v=>({id:v.id,count:v.nodes.length,examples:v.nodes.slice(0,3)}))})),null,2));
  await fs.writeFile(new URL('../runtime/viewer-evidence/report.json',import.meta.url),JSON.stringify(results,null,2));
  if(results.some(x=>!x.style_loaded || x.scroll>x.width+1 || x.violations.length)) process.exitCode=1;
} finally {await browser.close();}
