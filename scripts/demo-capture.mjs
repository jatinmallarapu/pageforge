/** Capture actual workbench interactions; no synthetic interface frames are rendered. */
import fs from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
const folder=new URL('../runtime/demo-frames/',import.meta.url);
await fs.mkdir(folder,{recursive:true});
const browser=await chromium.launch({headless:true});
try {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  page.setDefaultTimeout(15000);
  await page.goto('http://127.0.0.1:3000',{waitUntil:'networkidle'});
  await page.locator('.status-label.passed').waitFor();
  await page.locator('.results-header').scrollIntoViewIfNeeded();
  await page.screenshot({path:fileURLToPath(new URL('01-evidence.png',folder))});
  await page.getByRole('button',{name:/Compare before/}).click();
  const slider=page.getByRole('slider');
  await slider.press('End');
  await page.screenshot({path:fileURLToPath(new URL('02-before.png',folder))});
  await slider.press('Home');
  await page.screenshot({path:fileURLToPath(new URL('03-after.png',folder))});
  await page.getByRole('button',{name:/^history$/i}).click();
  await page.screenshot({path:fileURLToPath(new URL('04-history.png',folder))});
  await page.getByRole('button',{name:/Compare audiences/}).click();
  await page.screenshot({path:fileURLToPath(new URL('05-audiences.png',folder))});
  console.log('Captured evidence, before/after, trajectory and side-by-side audiences.');
} finally {await browser.close();}
