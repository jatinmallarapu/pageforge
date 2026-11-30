"""Explicit fault-injection fixtures exercise software behavior, not LLM generation quality."""

import html

from .models import Brand, Brief

DEFECTS = [
    "brand_color",
    "missing_cta",
    "horizontal_overflow",
    "banned_phrase",
    "missing_disclaimer",
    "a11y:image-alt",
    "a11y:color-contrast",
    "brand_font",
    "brand_spacing",
    "a11y:heading-order",
]


def text(value: str) -> str:
    return html.escape(value).replace("{", "&#123;").replace("}", "&#125;")


def page(brief: Brief, brand: Brand, defects: list[str] | None = None) -> str:
    source = """export default function App() {
  return <main data-pf-id="page" className="mx-auto" style={{maxWidth:"1120px",padding:24}}>
    <header data-pf-id="nav" className="flex items-center justify-between py-6">
      <a data-pf-id="wordmark" href="#contact" className="text-xl font-bold tracking-tight">PRODUCT</a>
      <span data-pf-id="nav-note" className="text-sm" style={{color:"var(--muted)"}}>A simpler way forward</span>
    </header>
    <section data-pf-id="hero" data-pf-section="hero" className="py-12" style={{maxWidth:"100%"}}>
      <p data-pf-id="eyebrow" className="mb-6 text-sm font-bold uppercase tracking-widest">FOR AUDIENCE</p>
      <h1 data-pf-id="headline" className="max-w-3xl text-5xl font-bold tracking-tight md:text-7xl" style={{color:"var(--ink)",fontFamily:"Arial"}}>A clearer path to GOAL.</h1>
      <p data-pf-id="description" className="mt-6 max-w-2xl text-xl" style={{color:"var(--muted)"}}>Bring your work into focus. PRODUCT helps AUDIENCE move from scattered tasks to one considered next step.</p>
      <div data-pf-id="cta-slot" className="mt-8"><a data-pf-id="cta" data-pf-role="cta" href="#contact" className="inline-block rounded-full px-6 py-3 font-bold" style={{backgroundColor:"var(--accent)",color:"var(--ink)"}}>CTA</a></div>
    </section>
    <section data-pf-id="features" data-pf-section="features" className="grid gap-6 py-8 md:grid-cols-3">
      <article data-pf-id="feature-1" className="rounded-2xl p-6" style={{backgroundColor:"var(--white)"}}><h2 data-pf-id="feature-title-1" className="text-xl font-bold">Clarity from the start</h2><p data-pf-id="feature-copy-1" className="mt-4">A focused workspace that keeps the essentials visible.</p></article>
      <article data-pf-id="feature-2" className="rounded-2xl p-6" style={{backgroundColor:"var(--white)"}}><h2 data-pf-id="feature-title-2" className="text-xl font-bold">Designed around you</h2><p data-pf-id="feature-copy-2" className="mt-4">Useful defaults, with room for your team's own process.</p></article>
      <article data-pf-id="feature-3" className="rounded-2xl p-6" style={{backgroundColor:"var(--white)"}}><h2 data-pf-id="feature-title-3" className="text-xl font-bold">One next step</h2><p data-pf-id="feature-copy-3" className="mt-4">Turn an open question into an action you can review.</p></article>
    </section>
    <section data-pf-id="proof" data-pf-section="proof" className="rounded-2xl p-8" style={{backgroundColor:"var(--accent)"}}>
      <h2 data-pf-id="proof-title" className="text-2xl font-bold">A workflow worth trying</h2>
      <p data-pf-id="proof-copy" className="mt-4">Illustrative product story: less switching between tools, more attention on the work that matters. This is sample copy, not a customer testimonial.</p>
      <img data-pf-id="illustration" width="32" height="32" alt="Abstract product mark" className="mt-4" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='32' height='32'%3E%3Ccircle cx='16' cy='16' r='12' fill='%23172c25'/%3E%3C/svg%3E" />
    </section>
    <footer data-pf-id="footer" data-pf-section="footer" id="contact" className="py-8">
      <p data-pf-id="footer-copy" className="font-bold">PRODUCT · Let's find your next step.</p>
      <p data-pf-id="disclaimer" data-pf-role="disclaimer" className="mt-4 text-sm" style={{color:"var(--muted)"}}>DISCLAIMER</p>
    </footer>
  </main>;
}
"""
    for key, value in {
        "PRODUCT": brief.product,
        "AUDIENCE": brief.audience,
        "GOAL": brief.goal,
        "CTA": brief.cta,
        "DISCLAIMER": brand.disclaimer,
    }.items():
        source = source.replace(key, text(value))
    for defect in defects or []:
        if defect == "brand_color":
            source = source.replace(
                'color:"var(--ink)",fontFamily', 'color:"#ff00ff",fontFamily', 1
            )
        elif defect == "missing_cta":
            start = source.index('<a data-pf-id="cta"')
            end = source.index("</a>", start) + 4
            source = source[:start] + source[end:]
        elif defect == "horizontal_overflow":
            source = source.replace(
                'style={{maxWidth:"100%"}}', 'style={{width:"1800px",maxWidth:"none"}}', 1
            )
        elif defect == "banned_phrase":
            source = source.replace(
                "Bring your work into focus.",
                "Bring your work into focus. " + text(brand.banned_phrases[0]) + ".",
                1,
            )
        elif defect == "missing_disclaimer":
            source = source.replace(text(brand.disclaimer), "", 1)
        elif defect == "a11y:image-alt":
            source = source.replace('alt="Abstract product mark"', "", 1)
        elif defect == "a11y:color-contrast":
            source = source.replace('color:"var(--muted)"', 'color:"#eeeeee"', 1)
        elif defect == "brand_font":
            source = source.replace('fontFamily:"Arial"', 'fontFamily:"Comic Sans MS"', 1)
        elif defect == "brand_spacing":
            source = source.replace(
                'maxWidth:"1120px",padding:24', 'maxWidth:"1120px",padding:13', 1
            )
        elif defect == "a11y:heading-order":
            source = source.replace(
                '<h2 data-pf-id="proof-title"', '<h4 data-pf-id="proof-title"', 1
            ).replace("A workflow worth trying</h2>", "A workflow worth trying</h4>", 1)
        else:
            raise ValueError(f"Unknown fixture defect {defect}")
    return source


def fixture_defects(brief: Brief) -> list[str]:
    # A fixed, documented schedule makes four software configurations comparable.
    index = sum(brief.id.encode()) % 5
    return [
        [],
        ["brand_color"],
        ["missing_cta", "banned_phrase"],
        ["horizontal_overflow", "missing_disclaimer", "brand_font"],
        ["brand_spacing", "brand_color", "missing_cta"],
    ][index]
