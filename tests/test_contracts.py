"""Reject unsafe configuration before it becomes CSS or an artifact path."""

import pytest
from pydantic import ValidationError

from pageforge.fixtures import page
from pageforge.models import Brand, Brief, RunRequest
from pageforge.storage import run_dir


@pytest.mark.parametrize("color", ["red;display:none", "#fff", "url(http://example.com)"])
def test_palette_rejects_css_injection(color):
    with pytest.raises(ValidationError):
        Brand(colors={**Brand().colors, "accent": color})


def test_required_tokens_and_fonts():
    with pytest.raises(ValidationError):
        Brand(colors={"ink": "#000000"})
    with pytest.raises(ValidationError):
        Brand(fonts=['Arial";background:url(x)'])


@pytest.mark.parametrize("identifier", ["../secrets", "a/b", "", "A" * 36])
def test_artifact_traversal_rejected(identifier):
    with pytest.raises(ValueError):
        run_dir(identifier)


def test_brief_text_is_escaped_inside_jsx():
    brief = Brief(
        id="escape", product="<script>{alert(1)}</script>", audience="Designers", goal="clarity"
    )
    source = page(brief, Brand())
    assert "<script>" not in source
    assert "&#123;alert(1)&#125;" in source


def test_variant_budget_and_section_names():
    brief = Brief(id="contract", product="P", audience="A", goal="G")
    with pytest.raises(ValidationError):
        RunRequest(brief=brief, audiences=["one"] * 5)
    with pytest.raises(ValidationError):
        Brief(
            id="contract", product="P", audience="A", goal="G", required_sections=['hero"] script']
        )
