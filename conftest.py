"""
Shared pytest fixtures for the VEXcode Workspace context menu suite.

Headed Chromium by default (Cloudflare in front of the VEXcode sites blocks
headless Chrome -- see README). The same tests run against every VEXcode
product: --base-url picks the site, sites.py holds the little that differs.
"""
import base64
import os
import re

import pytest

from pages import save_mock
from pages.workspace_page import WorkspacePage
from sign_in import context_args, open_page
from sites import SiteConfig, site_for_url

# The live Feedback server. A browser switch, so no test can ever reach it.
BLOCK_FEEDBACK_SERVER = "--host-resolver-rules=MAP *feedback*.vexcode.cloud ~NOTFOUND"


# --- Browser / context ------------------------------------------------------

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args, pytestconfig):
    # VEX_SLOWMO (default 500 ms) lets a person follow a headed run; use
    # VEX_SLOWMO=1 for unattended runs.
    slow_mo = pytestconfig.getoption("--slowmo") or int(os.environ.get("VEX_SLOWMO", 500))
    headless = os.environ.get("VEX_HEADLESS", "0").lower() in ("1", "true", "yes")
    return {**browser_type_launch_args, "headless": headless, "slow_mo": slow_mo,
            "args": [*browser_type_launch_args.get("args", []), BLOCK_FEEDBACK_SERVER]}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1600, "height": 900}}


@pytest.fixture
def context(new_context, base_url):
    return new_context(**context_args(base_url))     # signs in to protected test sites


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
    parser.addoption(
        "--cases", action="store", default=None,
        help="Run only these case IDs, e.g. CM-05,CM-43a (see TEST_CASES.md). Falls back to VEX_CASES.",
    )
    parser.addoption(
        "--skip-cases", action="store", default=None,
        help="Leave these case IDs out. Falls back to VEX_SKIP_CASES.",
    )


def _list_option(config, name: str) -> list:
    raw = config.getoption(f"--{name}") or os.environ.get("VEX_" + name.upper().replace("-", "_")) or ""
    return [x.strip() for x in raw.split(",") if x.strip()]


def _case_ids(item) -> set:
    """The case IDs in the test's name: test_cm13_cm14_ctrl_z_and_ctrl_y -> CM-13, CM-14."""
    ids = re.match(r"test_((?:[a-z]{2}\d+[a-z]?_)*)", item.function.__name__).group(1)
    return {f"{i[:2]}-{i[2:]}".upper() for i in ids.split("_") if i}


def pytest_collection_modifyitems(config, items):
    only = {c.upper() for c in _list_option(config, "cases")}
    skip = {c.upper() for c in _list_option(config, "skip-cases")}
    ids = {item: _case_ids(item) for item in items}
    unknown = (only | skip) - set().union(*ids.values()) if items else set()
    if unknown:
        raise pytest.UsageError(f"No test has the case ID {', '.join(sorted(unknown))} (see TEST_CASES.md)")
    keep = [i for i in items if (not only or ids[i] & only) and not ids[i] & skip]
    config.hook.pytest_deselected(items=[i for i in items if i not in set(keep)])
    items[:] = keep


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
    open_page(page, "/")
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
