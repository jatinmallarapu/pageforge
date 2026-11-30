/** Preservation tests protect unrelated JSX, not only the edited node's new value. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { instrument, applyPatches, digest } from './ast.mjs';
const source = 'export default function App(){return <main data-pf-id="root"><h1 data-pf-id="title" style={{color:"red"}}>Hello</h1><p data-pf-id="keep">Keep this exact copy.</p></main>}';
test('targeted style edit preserves adjacent component text', () => {
  const result = applyPatches(source,[{kind:'set_style',target:'title',key:'color',value:'var(--ink)'}],digest(source));
  assert.match(result.source,/Keep this exact copy\./);
  assert.match(result.source,/color:"var\(--ink\)"/);
  assert.equal(result.edits,1);
});
test('stale hash and arbitrary style properties are rejected', () => {
  assert.throws(()=>applyPatches(source,[], 'stale'),/hash/);
  assert.throws(()=>applyPatches(source,[{kind:'set_style',target:'title',key:'behavior',value:'evil'}],digest(source)),/allowlist/);
});
test('text patch escapes executable JSX', () => {
  const result=applyPatches(source,[{kind:'set_text',target:'title',value:'<script>{bad()}</script>'}],digest(source));
  assert.match(result.source,/&lt;script&gt;&#123;bad\(\)&#125;/);
  assert.match(result.source,/Keep this exact copy\./);
});
test('instrumentation preserves existing ids and maps source lines', () => {
  const result=instrument(source);
  assert.equal(result.map.title.file,'App.tsx');
  assert.equal(result.map.title.line,1);
  assert.throws(()=>instrument('<div data-pf-id="x"><p data-pf-id="x">Hi</p></div>'),/unique/);
});
