"""
Shared pytest fixtures for the VEXcode Workspace context menu suite.

Headed Chromium by default (Cloudflare in front of the VEXcode sites blocks
headless Chrome -- see README). The same tests run against every VEXcode
product: --base-url picks the site, sites.py holds the little that differs.
"""
import base64
import os

import pytest

from pages import save_mock
from pages.workspace_page import WorkspacePage
from sites import SiteConfig, site_for_url


# --- Browser / context ------------------------------------------------------

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args, pytestconfig):
    # VEX_SLOWMO (default 500 ms) lets a person follow a headed run; use
    # VEX_SLOWMO=1 for unattended runs.
    slow_mo = pytestconfig.getoption("--slowmo") or int(os.environ.get("VEX_SLOWMO", 500))
    headless = os.environ.get("VEX_HEADLESS", "0").lower() in ("1", "true", "yes")
    return {**browser_type_launch_args, "headless": headless, "slow_mo": slow_mo}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1600, "height": 900}}


# --- Options -----------------------------------------------------------------

def pytest_addoption(parser):
    parser.addoption(
        "--site", action="store", default=None,
        help="Which VEXcode product the site under test is: v5, 123, go, exp or iq. "
             "Falls back to VEX_SITE. Only needed for a test build whose URL doesn't show it.",
    )
    parser.addoption(
        "--sites", action="store", default=None,
        help="Comma-separated site URLs to run the whole suite against, once per site. "
             "Falls back to VEX_SITES.",
    )


def _requested_sites(config) -> list:
    raw = config.getoption("--sites") or os.environ.get("VEX_SITES")
    return [s.strip().rstrip("/") + "/" for s in raw.split(",") if s.strip()] if raw else []


def pytest_generate_tests(metafunc):
    if "base_url" in metafunc.fixturenames:
        sites = _requested_sites(metafunc.config)
        if len(sites) > 1:
            metafunc.parametrize("base_url", sites)


@pytest.fixture
def site(base_url, pytestconfig) -> SiteConfig:
    override = pytestconfig.getoption("--site") or os.environ.get("VEX_SITE")
    return site_for_url(base_url, override)


# --- App fixture -------------------------------------------------------------

@pytest.fixture
def workspace(page, site) -> WorkspacePage:
    """VEXcode on a fresh Blocks project (only the "when started" block).
    Every test gets a new browser context, so nothing one test does carries
    over to the next. The Save dialog is replaced by a fake (pages/save_mock.py)
    so a save never opens a real Windows dialog."""
    save_mock.install(page)
    page.goto("/", timeout=60000)
    ws = WorkspacePage(page, site)
    ws.wait_until_loaded()
    ws.close_startup_whats_new()
    ws.wait_for_blockly()
    return ws


# --- Screenshot on failure (pytest-html) -----------------------------------------

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when not in ("setup", "call") or not report.failed:
        return
    page = item.funcargs.get("page")
    pytest_html = item.config.pluginmanager.getplugin("html")
    if page is None or pytest_html is None:
        return
    try:
        shot = base64.b64encode(page.screenshot(full_page=True)).decode("ascii")
    except Exception:
        return
    extras = getattr(report, "extras", [])
    extras.append(pytest_html.extras.image(shot, mime_type="image/png"))
    report.extras = extras
