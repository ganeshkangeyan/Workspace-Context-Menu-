"""
Per-site settings for the Workspace context menu suite.

The right-click menu on an empty spot of the Blocks workspace is Blockly's
own menu, built the same way on every VEXcode web product. So the tests and
page objects are shared; only a little per-product data lives here.

Which block a test drags in is NOT listed here: tests take blocks from the
product's own toolbox (see WorkspacePage.drag_block_from_toolbox), so the
same test works whatever blocks a product has.
"""
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

# Workspace menu items, in order (live V5 4.68, 2026-12-12). The delete item
# reads "Delete Block" with one block and "Delete Blocks" with more.
MENU_ITEMS = ("Undo", "Redo", "Clean up Blocks", "Delete Block", "Add Note")


@dataclass(frozen=True)
class SiteConfig:
    key: str                  # short id: v5 / 123 / go / exp / iq
    product: str              # e.g. "VEXcode V5"
    project_extension: str    # Blocks project file extension (Ctrl+S save name)


SITES = {
    "codev5.vex.com": SiteConfig("v5", "VEXcode V5", ".v5blocks"),
    "code123.vex.com": SiteConfig("123", "VEXcode 123", ".123blocks"),
    "codego.vex.com": SiteConfig("go", "VEXcode GO", ".goblocks"),
    "codeexp.vex.com": SiteConfig("exp", "VEXcode EXP", ".expblocks"),
    "codeiq.vex.com": SiteConfig("iq", "VEXcode IQ", ".iqblocks"),
}


def site_by_name(name: str) -> SiteConfig:
    """Look a site up by its short key ("v5", "123", "go", "exp", "iq")
    or its production host ("codev5.vex.com")."""
    name = name.strip().lower()
    for host, cfg in SITES.items():
        if name in (cfg.key, host):
            return cfg
    raise KeyError(f"Unknown site {name!r}. Use one of: {', '.join(c.key for c in SITES.values())}.")


def site_for_url(url: str, override: Optional[str] = None) -> SiteConfig:
    """Settings for the site at `url`. `override` (--site / VEX_SITE) names
    the product directly, for a test build whose URL doesn't show it;
    otherwise the product's production host or any subdomain of it
    (staging.codev5.vex.com) is recognised."""
    if override:
        return site_by_name(override)
    host = urlparse(url).hostname or ""
    for known, cfg in SITES.items():
        if host == known or host.endswith("." + known):
            return cfg
    keys = "|".join(c.key for c in SITES.values())
    raise KeyError(f"Can't tell which VEXcode product {host!r} is. For a test build, pass "
                   f"--site=<{keys}> (or set VEX_SITE).")
