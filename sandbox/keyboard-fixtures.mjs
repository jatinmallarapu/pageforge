/** Local browser regression cohort for keyboard findings (separate from axe). */
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { check, viewports } from './check.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const { brand, brief } = JSON.parse(await fs.readFile(path.join(root, 'evals/briefs/00.json'), 'utf8'));
const all = Object.keys(viewports);
const focus = 'keyboard:focus-invisible';
const order = 'keyboard:tab-order';
const standardButton = '<button data-pf-id="control">Continue</button>';
const fixtures = [
  {
    name: 'outline-removed',
    controls: standardButton,
    css: '[data-pf-id="control"]:focus-visible { outline: none; }',
    expected: { code: focus, node: 'control', viewports: all },
  },
  {
    name: 'transparent-outline',
    controls: '<a data-pf-id="control" href="#instructions">Read instructions</a>',
    css: '[data-pf-id="control"]:focus-visible { outline: 3px solid transparent; }',
    expected: { code: focus, node: 'control', viewports: all },
  },
  {
    name: 'mobile-outline-removed',
    controls: standardButton,
    css: '@media (max-width: 500px) { [data-pf-id="control"]:focus-visible { outline-width: 0; } }',
    expected: { code: focus, node: 'control', viewports: ['mobile'] },
  },
  {
    name: 'scroll-without-indicator',
    controls: `<div data-pf-id="spacer"></div>${standardButton}`,
    css: '[data-pf-id="spacer"] { height: 1200px; } [data-pf-id="control"]:focus-visible { outline: none; }',
    expected: { code: focus, node: 'control', viewports: all },
  },
  {
    name: 'positive-tabindex-jump',
    controls: '<button data-pf-id="first">First</button><button data-pf-id="second" tabIndex={1}>Second</button>',
    expected: { code: order, node: 'first', viewports: all },
  },
  {
    name: 'reversed-flex-row',
    controls: '<div data-pf-id="row"><button data-pf-id="first">First</button><button data-pf-id="second">Second</button></div>',
    css: '[data-pf-id="row"] { display: flex; flex-direction: row-reverse; justify-content: flex-end; gap: 16px; }',
    expected: { code: order, node: 'second', viewports: all },
  },
  { name: 'native-indicator', controls: standardButton },
  {
    name: 'native-text-caret',
    controls: '<input data-pf-id="control" aria-label="Name" />',
    css: '[data-pf-id="control"]:focus-visible { outline: none; }',
  },
  {
    name: 'custom-shadow',
    controls: standardButton,
    css: '[data-pf-id="control"]:focus-visible { outline: none; box-shadow: 0 0 0 3px #1560bd; }',
  },
  {
    name: 'custom-pseudo-element',
    controls: standardButton,
    css: '[data-pf-id="control"] { position: relative; } [data-pf-id="control"]:focus-visible { outline: none; }'
      + '[data-pf-id="control"]:focus-visible::after { content: ""; position: absolute; inset: -3px; border: 2px solid #1560bd; }',
  },
  {
    name: 'focus-within-ring',
    controls: `<div data-pf-id="wrapper">${standardButton}</div>`,
    css: '[data-pf-id="wrapper"] { display: inline-block; } [data-pf-id="wrapper"]:focus-within { outline: 3px solid #1560bd; }'
      + '[data-pf-id="control"]:focus-visible { outline: none; }',
  },
  {
    name: 'skip-link-enters-view',
    controls: '<a data-pf-id="control" href="#instructions">Skip to instructions</a>',
    css: '[data-pf-id="control"] { position: absolute; top: -60px; }'
      + '[data-pf-id="control"]:focus-visible { top: 12px; outline: none; }',
  },
  {
    name: 'rtl-flex-order',
    controls: '<div data-pf-id="row" dir="rtl"><button data-pf-id="first">First</button><button data-pf-id="second">Second</button></div>',
    css: '[data-pf-id="row"] { display: flex; gap: 16px; }',
  },
  {
    name: 'disabled-and-programmatic-only',
    controls: '<button data-pf-id="disabled" disabled>Disabled</button><button data-pf-id="programmatic" tabIndex={-1}>Programmatic</button><button data-pf-id="control">Continue</button>',
    css: '[data-pf-id="disabled"], [data-pf-id="programmatic"] { outline: none; }',
  },
];

function source({ controls, css = '' }) {
  return `export default function App() {
  return <main data-pf-id="page" style={{ fontFamily: 'Arial', padding: 24 }}>
    <style>{${JSON.stringify(css)}}</style>
    <section data-pf-section="hero">
      <h1 id="instructions">Workshop instructions</h1>
      <p>Move through the controls with your keyboard.</p>
      ${controls}
    </section>
    <footer><a href="#instructions" data-pf-role="cta">View instructions</a>
      <p>${brand.disclaimer}</p>
    </footer>
  </main>;
}`;
}

const folder = path.join(root, 'runtime');
await fs.mkdir(folder, { recursive: true });
const scratch = await fs.mkdtemp(path.join(folder, 'keyboard-'));
const results = [];
const browser = await chromium.launch({ headless: true, args: ['--disable-gpu'] });
const chromiumVersion = browser.version();
try {
  for (const fixture of fixtures) {
    const report = await check({ source: source(fixture), brand, brief: { ...brief, required_sections: ['hero'] },
      folder: path.join(scratch, fixture.name) }, browser);
    if (!report.build.passed || report.consoleErrors.length) throw new Error(`${fixture.name}: browser fixture failed`);
    const findings = report.issues.filter(item => item.code.startsWith('keyboard:'));
    const expected = (fixture.expected?.viewports ?? []).map(viewport =>
      `${fixture.expected.code}|${fixture.expected.node}|${viewport}`);
    const observed = [...new Set(findings.map(item => `${item.code}|${item.node}|${item.viewport}`))];
    const missed = expected.filter(key => !observed.includes(key));
    const unexpected = observed.filter(key => !expected.includes(key));
    results.push({ name: fixture.name, expected, observed, missed, unexpected, findings });
  }
} finally {
  await browser.close();
  await fs.rm(scratch, { recursive: true, force: true });
}
const bad = results.filter(fixture => fixture.expected.length);
const clean = results.filter(fixture => !fixture.expected.length);
const summary = {
  chromium: chromiumVersion, node: process.version, viewports,
  seeded: bad.length, missedSeeds: bad.filter(item => item.missed.length).length,
  clean: clean.length, falsePositivePages: clean.filter(item => item.unexpected.length).length,
  missedFindings: results.reduce((count, item) => count + item.missed.length, 0),
  unexpectedFindings: results.reduce((count, item) => count + item.unexpected.length, 0),
  fixtures: results,
};
const destination = path.resolve(process.argv[2] || path.join(folder, 'keyboard.json'));
await fs.mkdir(path.dirname(destination), { recursive: true });
await fs.writeFile(destination, JSON.stringify(summary, null, 2) + '\n');
console.log(`Keyboard fixtures: ${bad.length - summary.missedSeeds}/${bad.length} seeded pages caught, `
  + `${summary.falsePositivePages}/${clean.length} clean pages flagged (${summary.unexpectedFindings} unexpected findings).`);
if (summary.missedFindings || summary.unexpectedFindings) process.exitCode = 1;
