# Why a landing page has to earn its green

Generating a plausible React component is easy to demonstrate. Knowing what the browser actually renders is a more useful engineering problem. PageForge treats a generated page as a hypothesis and keeps the evidence behind each pass or escalation.

The first lesson came from a false positive. A desktop container centered with `margin: auto` had a 160-pixel used margin. A naive spacing validator rejected it because 160 was not a brand token. Reading only the used value lost the intent of the CSS. The validator now distinguishes `auto` with CSS Typed OM, and clean-page controls accompany the defect tests.

The second lesson was about repair precision. “Wrong brand color” gives a model little context. A finding with a DOM selector, computed RGB value, allowed palette and App.tsx line has a much smaller search space. PageForge binds that node to a JSX identifier and applies a source-hash-checked ts-morph edit. Tests verify that adjacent copy survives, not just that the requested value changes.

The third lesson was about claims. A deterministic fixture repair oracle is useful for testing the agent loop, but its pass rate is not an LLM quality score. Likewise, suppressing known fault classes through memory proves that retrieval is wired correctly, not that a real model learned to design better pages. The benchmark therefore separates synthetic generation from real browser verification and publishes the fault schedule.

The measured table will be filled from the completed benchmark JSON. The next research step is a separately labeled live-model cohort with repeated seeds, recorded prices and human-calibrated visual judgments. Until then, the defensible claim is smaller: the pipeline can detect known faults, preserve unaffected JSX during supported repairs and stop rather than inventing success.

Personal project; not affiliated with Coframe. [Source and reproduction](https://github.com/jatinmallarapu/pageforge).
