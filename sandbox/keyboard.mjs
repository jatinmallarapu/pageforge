/** Sample actual Tab stops using the focused DOM and computed CSS. */
export async function keyboardFindings(page, sourceMap, viewport) {
  const inspectFocus = await page.evaluateHandle(() => {
    const selection = 'a[href], area[href], button, input, select, textarea, summary, '
      + '[tabindex], [contenteditable], audio[controls], video[controls]';
    const baseline = new WeakMap();
    const visited = new Set();
    let previous = null;

    const isPainted = (color) => color !== 'transparent'
      && !/(?:rgba\([^)]*,\s*|\/\s*)0(?:\.0+)?%?\s*\)$/i.test(color);
    const hasShadow = (shadow) => shadow !== 'none'
      && (shadow.match(/(?:rgba?|hsla?|color)\([^)]*\)/g) ?? []).some(isPainted);
    const onScreen = (el) => {
      const rect = el.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0 || rect.right <= 0 || rect.bottom <= 0
          || rect.left >= innerWidth || rect.top >= innerHeight) return false;
      if (getComputedStyle(el).visibility !== 'visible') return false;
      for (let item = el; item; item = item.parentElement) {
        if (getComputedStyle(item).opacity === '0') return false;
      }
      return true;
    };
    const indicatorStyles = (el, pseudo) => {
      const css = getComputedStyle(el, pseudo);
      if (css.display === 'none' || css.visibility !== 'visible' || css.opacity === '0'
          || (pseudo && ['none', 'normal'].includes(css.content))) return '';
      const outline = !['none', 'hidden'].includes(css.outlineStyle) && parseFloat(css.outlineWidth) > 0
        && isPainted(css.outlineColor) ? css.outline + ' ' + css.outlineOffset : '';
      const border = ['Top', 'Right', 'Bottom', 'Left'].map(side => {
        const kind = css[`border${side}Style`];
        const width = css[`border${side}Width`];
        const color = css[`border${side}Color`];
        return !['none', 'hidden'].includes(kind) && parseFloat(width) > 0 && isPainted(color)
          ? `${width} ${kind} ${color}` : '';
      });
      const background = !pseudo || isPainted(css.backgroundColor) ? css.backgroundColor : '';
      const content = !pseudo || !['""', "''"].includes(css.content);
      return [outline, ...border, hasShadow(css.boxShadow) ? css.boxShadow : '', background,
        css.backgroundImage === 'none' ? '' : css.backgroundImage,
        content ? `${css.color} ${css.fontWeight} ${css.textDecoration}` : ''].join('|').replace(/^\|+$/, '');
    };
    const styles = (el) => [indicatorStyles(el, null), indicatorStyles(el, '::before'), indicatorStyles(el, '::after')];
    const hasCaret = (el) => {
      const acceptsText = el.isContentEditable
        || (el instanceof HTMLTextAreaElement && !el.readOnly)
        || (el instanceof HTMLInputElement && !el.readOnly
            && ['text', 'search', 'tel', 'url', 'email', 'password', 'number'].includes(el.type));
      return acceptsText && isPainted(getComputedStyle(el).caretColor);
    };
    const position = (el) => {
      const css = getComputedStyle(el);
      return [css.top, css.left, css.transform, css.clipPath, css.visibility, css.opacity].join('|');
    };
    const selector = (el) => {
      const id = el.getAttribute('data-pf-id');
      const mapped = id ? `[data-pf-id="${CSS.escape(id)}"]` : '';
      if (mapped && document.querySelectorAll(mapped).length === 1) return mapped;
      if (el.id && document.querySelectorAll(`#${CSS.escape(el.id)}`).length === 1) return `#${CSS.escape(el.id)}`;
      const path = [];
      for (let item = el; item; item = item.parentElement) {
        const siblings = Array.from(item.parentElement?.children ?? []).filter(other => other.localName === item.localName);
        path.unshift(`${CSS.escape(item.localName)}:nth-of-type(${Math.max(1, siblings.indexOf(item) + 1)})`);
      }
      return path.join(' > ');
    };
    const visualBackwards = (first, second) => {
      const parent = first.parentElement;
      if (!parent || parent !== second.parentElement) return false;
      const layout = getComputedStyle(parent);
      if (!['flex', 'inline-flex', 'grid', 'inline-grid'].includes(layout.display)
          || layout.writingMode !== 'horizontal-tb') return false;
      const aStyle = getComputedStyle(first), bStyle = getComputedStyle(second);
      if (!layout.flexDirection.endsWith('reverse') && aStyle.order === bStyle.order
          && aStyle.gridRowStart === bStyle.gridRowStart && aStyle.gridColumnStart === bStyle.gridColumnStart) return false;
      const a = first.getBoundingClientRect(), b = second.getBoundingClientRect();
      const sameRow = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
      const sameColumn = Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2;
      if (sameRow) return layout.direction === 'rtl' ? b.right > a.right + 2 : b.left < a.left - 2;
      return sameColumn && b.top < a.top - 2;
    };

    if (document.activeElement !== document.body) {
      const tabindex = document.body.getAttribute('tabindex');
      document.body.setAttribute('tabindex', '-1');
      document.body.focus({ preventScroll: true });
      if (tabindex === null) document.body.removeAttribute('tabindex');
      else document.body.setAttribute('tabindex', tabindex);
    }
    for (const el of document.querySelectorAll(selection)) {
      for (let item = el; item && !baseline.has(item); item = item.parentElement) {
        baseline.set(item, { visible: onScreen(item), styles: styles(item), position: position(item) });
      }
    }

    return async () => {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const el = document.activeElement;
      if (!el || el === document.body || el === document.documentElement || visited.has(el)) return null;
      visited.add(el);
      const findings = [];
      const current = selector(el);
      const node = el.closest('[data-pf-id]')?.getAttribute('data-pf-id') || 'root';
      const add = (code, expected, actual, message) => findings.push({ code, node, selector: current, expected, actual, message });
      if (baseline.has(el)) {
        const visible = onScreen(el);
        // A hidden skip link may move into view on focus. Also accept an
        // indication on a focus-within ancestor or on a painted pseudo-element.
        const original = baseline.get(el);
        let indicated = visible && (hasCaret(el) || (!original.visible && position(el) !== original.position));
        for (let item = el; visible && !indicated && item; item = item.parentElement) {
          const before = baseline.get(item);
          if (before) indicated = styles(item).some((value, index) => value && value !== before.styles[index]);
        }
        if (!indicated) add('keyboard:focus-invisible', 'visible keyboard focus indicator',
          visible ? 'no painted focus style change observed' : 'focused element is outside the visible area',
          'Tab reached this element without an observed visible focus indicator');
      }
      if (previous) {
        const backwardsInDom = (previous.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_PRECEDING) !== 0;
        const priorityMove = backwardsInDom && (previous.tabIndex > 0 || el.tabIndex > 0);
        if (priorityMove || visualBackwards(previous, el)) add('keyboard:tab-order',
          priorityMove ? 'tab order follows DOM order' : 'tab order follows the visual order of sibling controls',
          `${selector(previous)} → ${current}`, priorityMove
            ? 'A positive tabindex moved keyboard focus backwards through the DOM'
            : 'Tab moved backwards between visually reordered sibling controls');
      }
      previous = el;
      return findings;
    };
  });

  const findings = [];
  try {
    // Bound each probe and stop when focus leaves the document or cycles.
    for (let step = 0; step < 80; step++) {
      await page.keyboard.press('Tab');
      const current = await inspectFocus.evaluate(inspect => inspect());
      if (current === null) break;
      findings.push(...current.map(item => ({ ...item, ...sourceMap[item.node], viewport })));
    }
  } finally {
    await inspectFocus.dispose();
  }
  return findings;
}
