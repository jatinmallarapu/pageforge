/** A separate audit records Lighthouse findings without contaminating functional pass rates. */
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import lighthouse from 'lighthouse';
import { launch } from 'chrome-launcher';
import { chromium } from 'playwright';
const root = path.resolve(process.argv[2], 'dist');
const server = http.createServer(async (req,res) => {
  try {
    const pathname = decodeURIComponent(new URL(req.url,'http://localhost').pathname);
    const file = path.resolve(root,'.'+(pathname==='/'?'/index.html':pathname));
    if (!file.startsWith(root+path.sep)) {res.writeHead(403).end();return;}
    res.setHeader('Content-Type',({'.js':'text/javascript','.css':'text/css','.html':'text/html'})[path.extname(file)] || 'application/octet-stream');
    res.end(await fs.readFile(file));
  } catch {res.writeHead(404).end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let chrome;
try {
  chrome=await launch({chromePath:chromium.executablePath(),chromeFlags:['--headless=new','--no-sandbox','--disable-dev-shm-usage']});
  const report=await lighthouse(`http://127.0.0.1:${server.address().port}`,{port:chrome.port,output:'json',logLevel:'error',onlyCategories:['performance','accessibility','best-practices','seo']});
  console.log(JSON.stringify({lighthouse_version:report.lhr.lighthouseVersion,form_factor:report.lhr.configSettings.formFactor,
    scores:Object.fromEntries(Object.entries(report.lhr.categories).map(([key,value])=>[key,value.score])),
    lcp_ms:report.lhr.audits['largest-contentful-paint'].numericValue,
    cls:report.lhr.audits['cumulative-layout-shift'].numericValue,
    scope:'one generated fixture page; simulated mobile audit; not a conversion or field-performance estimate'}));
} finally {await chrome?.kill();await new Promise(resolve=>server.close(resolve));}
