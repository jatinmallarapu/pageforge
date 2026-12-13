/** Build one generated file, run three real Chromium viewports, and return grounded findings. */
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';
import react from '@vitejs/plugin-react';
import tailwind from '@tailwindcss/vite';
import { chromium } from 'playwright';
import { instrument, digest } from './ast.mjs';
import { keyboardFindings } from './keyboard.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const axe = await fs.readFile(path.join(here, '../node_modules/axe-core/axe.min.js'), 'utf8');
export const viewports = { mobile: { width: 390, height: 844 }, tablet: { width: 768, height: 1024 }, desktop: { width: 1440, height: 1000 } };

export async function check(data, sharedBrowser = null) {
  const started = performance.now();
  const folder = path.resolve(data.folder);
  await fs.mkdir(folder, { recursive: true });
  const annotated = instrument(data.source);
  await fs.writeFile(path.join(folder, 'App.tsx'), annotated.source);
  await fs.writeFile(path.join(folder, 'index.html'), '<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>PageForge preview</title></head><body><div id="root"></div><script type="module" src="/main.tsx"></script></body></html>');
  await fs.writeFile(path.join(folder, 'main.tsx'), 'import React from "react";import{createRoot}from"react-dom/client";import App from "./App";import "./style.css";createRoot(document.getElementById("root")!).render(<App/>);');
  const tokens = Object.entries(data.brand.colors).map(([key,value]) => `--${key}:${value}`).join(';');
  await fs.writeFile(path.join(folder, 'style.css'), `@import "tailwindcss";@source "./App.tsx";:root{${tokens}}body{margin:0;background:var(--surface);color:var(--ink);font-family:Arial,sans-serif}*{box-sizing:border-box}`);
  const issues = [], screenshots = {}, consoleErrors = [];
  const result = { issues, screenshots, consoleErrors, source: annotated.source, sourceHash: digest(annotated.source), viewports: {}, build: { passed: false } };
  try {
    await build({ root: folder, configFile: false, logLevel: 'silent', plugins: [react(), tailwind()],
      build: { outDir: 'dist', emptyOutDir: true, sourcemap: false } });
    result.build.passed = true;
  } catch (error) {
    issues.push({ code: 'build_error', message: String(error.message).slice(0, 2000), selector: '', node: '', file: 'App.tsx', line: 1, expected: 'valid React/TypeScript', actual: 'build failed', viewport: 'all' });
    return { ...result, passed: false, latency_ms: performance.now() - started };
  }
  const mime = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' };
  const root = path.join(folder, 'dist');
  const server = http.createServer(async (req, res) => {
    try {
      const relative = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
      const target = path.resolve(root, '.' + (relative === '/' ? '/index.html' : relative));
      if (!target.startsWith(root + path.sep)) { res.writeHead(403).end(); return; }
      res.setHeader('Content-Type', mime[path.extname(target)] || 'application/octet-stream');
      res.end(await fs.readFile(target));
    } catch { res.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  let browser;
  try {
    browser = sharedBrowser || await chromium.launch({ headless: true, args: process.env.PF_CONTAINER ? ['--no-sandbox'] : [] });
    for (const [viewport, size] of Object.entries(viewports)) {
      const page = await browser.newPage({ viewport: size, deviceScaleFactor: 1 });
      await page.route('**/*', route => route.request().url().startsWith(origin + '/')
        || route.request().url().startsWith('data:') ? route.continue() : route.abort());
      page.on('pageerror', error => consoleErrors.push(String(error.message).slice(0, 500)));
      await page.goto(origin, { waitUntil: 'load', timeout: 15000 });
      await page.addScriptTag({ content: axe });
      const findings = await page.evaluate(({ brand, brief, sourceMap, viewport }) => {
        const out = [];
        const add = (code, el, expected, actual, message) => {
          const node = el?.closest('[data-pf-id]')?.getAttribute('data-pf-id') || 'root';
          out.push({ code, node, selector: `[data-pf-id="${node}"]`, ...sourceMap[node],
            expected: String(expected), actual: String(actual).slice(0, 500), message, viewport });
        };
        const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
        const probe = document.createElement('span'); document.body.append(probe);
        const allowed = Object.values(brand.colors).map(value => { probe.style.color = value; return getComputedStyle(probe).color; }); probe.remove();
        const elements = [...document.querySelectorAll('[data-pf-id]')].filter(visible);
        for (const el of elements) {
          const style = getComputedStyle(el), rect = el.getBoundingClientRect();
          const directText = [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
          if (directText && !allowed.includes(style.color)) add('brand_color', el, allowed.join(', '), style.color, 'Text color is not a brand token');
          if (!['rgba(0, 0, 0, 0)', 'transparent'].includes(style.backgroundColor) && !allowed.includes(style.backgroundColor))
            add('brand_color', el, allowed.join(', '), style.backgroundColor, 'Background color is not a brand token');
          if (directText && !brand.fonts.some(font => style.fontFamily.split(',')[0].replaceAll('"', '').trim() === font))
            add('brand_font', el, brand.fonts.join(', '), style.fontFamily, 'Font is outside the brand family');
          for (const key of ['paddingTop','paddingRight','paddingBottom','paddingLeft','marginTop','marginRight','marginBottom','marginLeft','rowGap','columnGap']) {
            const cssKey = key.replace(/[A-Z]/g, c => "-" + c.toLowerCase());
            if (key.startsWith("margin") && el.computedStyleMap?.().get(cssKey)?.toString() === "auto") continue;
            const value = parseFloat(style[key]);
            if (Number.isFinite(value) && !brand.spacing.some(token => Math.abs(token - value) < 0.1))
              add('brand_spacing', el, brand.spacing.join(', '), `${key}: ${value}px`, 'Spacing is outside the token scale');
          }
          if (rect.right > innerWidth + 1 || rect.left < -1) add('horizontal_overflow', el, `within ${innerWidth}px viewport`, `${Math.round(rect.width)}px`, 'Element extends outside viewport');
          if (directText) for (const phrase of brand.banned_phrases)
            if (el.textContent.toLowerCase().includes(phrase.toLowerCase())) add('banned_phrase', el, `exclude: ${phrase}`, el.textContent, 'Copy contains a banned phrase');
        }
        const cta = [...document.querySelectorAll('[data-pf-role="cta"]')].find(el => visible(el) && el.textContent.trim());
        if (!cta) add('missing_cta', document.querySelector('[data-pf-id="cta-slot"]'), brief.cta, '', 'No visible call to action');
        if (!document.body.innerText.includes(brand.disclaimer)) add('missing_disclaimer', document.querySelector('[data-pf-id="disclaimer"]') || document.querySelector('footer'), brand.disclaimer, '', 'Required disclaimer is absent');
        for (const section of brief.required_sections) if (!document.querySelector(`[data-pf-section="${section}"]`))
          add('missing_section', document.querySelector('main'), section, '', 'Required section is absent');
        return out;
      }, { brand: data.brand, brief: data.brief, sourceMap: annotated.map, viewport });
      issues.push(...findings);
      const accessibility = await page.evaluate(async () => await window.axe.run(document, { resultTypes: ['violations'], reporter: 'v2' }));
      for (const violation of accessibility.violations.filter(v => ['serious','critical'].includes(v.impact) || v.id === 'heading-order')) {
        for (const item of violation.nodes) {
          const selector = item.target[0];
          const node = await page.locator(selector).first().evaluate(el => el.closest('[data-pf-id]')?.getAttribute('data-pf-id') || 'root').catch(() => 'root');
          issues.push({ code: `a11y:${violation.id}`, node, selector, ...annotated.map[node], viewport,
            expected: violation.help, actual: item.failureSummary || '', message: violation.description });
        }
      }
      const filename = `${viewport}.png`;
      await page.screenshot({ path: path.join(folder, filename), fullPage: true, animations: 'disabled' });
      screenshots[viewport] = filename;
      const keyboard = await keyboardFindings(page, annotated.map, viewport);
      issues.push(...keyboard);
      result.viewports[viewport] = { ...size, axe_violations: accessibility.violations.length, keyboard_findings: keyboard.length };
      await page.close();
    }
  } finally { if (!sharedBrowser) await browser?.close(); await new Promise(resolve => server.close(resolve)); }
  for (const error of consoleErrors) issues.push({ code: 'runtime_error', node: '', selector: '', file: 'App.tsx', line: 1, viewport: 'all', expected: 'no browser exception', actual: error, message: error });
  return { ...result, passed: issues.length === 0, latency_ms: performance.now() - started };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  let input = ''; for await (const part of process.stdin) input += part;
  try { console.log(JSON.stringify(await check(JSON.parse(input)))); }
  catch (error) { console.error(error.stack); process.exitCode = 1; }
}
