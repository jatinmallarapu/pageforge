/** JSX node identifiers bind browser evidence to small, preconditioned AST edits. */
import { Project, SyntaxKind } from 'ts-morph';
import { createHash } from 'node:crypto';

export const digest = text => createHash('sha256').update(text).digest('hex');
const openingNodes = sf => sf.getDescendants().filter(n =>
  [SyntaxKind.JsxOpeningElement, SyntaxKind.JsxSelfClosingElement].includes(n.getKind()));
const idOf = node => node.getAttribute('data-pf-id')?.getInitializer()?.getLiteralValue?.();
function parse(source) {
  const project = new Project({ useInMemoryFileSystem: true, skipAddingFilesFromTsConfig: true });
  return project.createSourceFile('App.tsx', source);
}
export function instrument(source) {
  const sf = parse(source);
  let count = 0;
  for (const node of openingNodes(sf)) {
    if (!node.getAttribute('data-pf-id'))
      node.addAttribute({ name: 'data-pf-id', initializer: JSON.stringify(`node-${count++}`) });
  }
  const map = Object.fromEntries(openingNodes(sf).map(n => [idOf(n),
    { file: 'App.tsx', line: n.getStartLineNumber() }]));
  if (Object.keys(map).length !== openingNodes(sf).length)
    throw new Error('JSX data-pf-id values must be unique static strings');
  return { source: sf.getFullText(), map };
}
const escapeText = text => String(text).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('{', '&#123;').replaceAll('}', '&#125;');
const styles = new Set(['color', 'backgroundColor', 'width', 'maxWidth', 'padding',
  'margin', 'gap', 'fontFamily', 'overflowX']);
export function applyPatches(source, patches, expectedHash) {
  if (digest(source) !== expectedHash) throw new Error('Stale source: hash precondition failed');
  if (patches.length > 30) throw new Error('Patch batch exceeds 30 edits');
  const sf = parse(source);
  for (const patch of patches) {
    const node = openingNodes(sf).find(n => idOf(n) === patch.target);
    if (!node) throw new Error(`No JSX node ${patch.target}`);
    if (patch.kind === 'set_style') {
      if (!styles.has(patch.key) || !['number', 'string'].includes(typeof patch.value))
        throw new Error('Style edit is outside the allowlist');
      let attr = node.getAttribute('style');
      if (!attr) attr = node.addAttribute({ name: 'style', initializer: '{{}}' });
      const object = attr.getInitializer()?.getExpression?.();
      if (object?.getKind() !== SyntaxKind.ObjectLiteralExpression)
        throw new Error('Only literal JSX style objects can be patched');
      const existing = object.getProperty(patch.key);
      if (existing && existing.getKind() !== SyntaxKind.PropertyAssignment)
        throw new Error('Computed/spread styles require human review');
      if (existing) existing.setInitializer(JSON.stringify(patch.value));
      else object.addPropertyAssignment({ name: patch.key, initializer: JSON.stringify(patch.value) });
    } else if (patch.kind === 'set_attribute') {
      if (!['alt', 'aria-label'].includes(patch.key)) throw new Error('Attribute is not allowed');
      const old = node.getAttribute(patch.key);
      if (old) old.setInitializer(JSON.stringify(String(patch.value)));
      else node.addAttribute({ name: patch.key, initializer: JSON.stringify(String(patch.value)) });
    } else if (['set_text', 'add_cta', 'add_disclaimer'].includes(patch.kind)) {
      const parent = node.getParent();
      if (parent.getKind() !== SyntaxKind.JsxElement) throw new Error('Target has no JSX children');
      const text = escapeText(patch.value);
      const body = patch.kind === 'add_cta'
        ? `<a data-pf-id="repaired-cta" data-pf-role="cta" href="#contact" className="inline-block rounded-full px-6 py-3 font-bold" style={{backgroundColor:"var(--accent)",color:"var(--ink)"}}>${text}</a>`
        : patch.kind === 'add_disclaimer'
          ? `<p data-pf-id="repaired-disclaimer" data-pf-role="disclaimer">${text}</p>` : text;
      sf.replaceText([parent.getOpeningElement().getEnd(), parent.getClosingElement().getStart()], body);
    } else throw new Error(`Unsupported patch kind ${patch.kind}`);
  }
  return { source: sf.getFullText(), beforeHash: expectedHash, afterHash: digest(sf.getFullText()),
    edits: patches.length, strategy: 'ts-morph-targeted' };
}
