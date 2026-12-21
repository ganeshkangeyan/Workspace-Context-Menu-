"""
Workspace context menu: the menu itself, its starting state, and closing it.
CM-01..CM-05 (TEST_CASES.md).

A new project already has the "when started" block, so Delete Block is
enabled from the start (it can be deleted).
"""
import pytest
from playwright.sync_api import expect

from sites import MENU_ITEMS

pytestmark = pytest.mark.menu


def test_cm01_menu_lists_items_in_order(workspace):
    """CM-01: right-click an empty spot -> Undo, Redo, Clean up Blocks,
    Delete Block, Add Note, in that order."""
    workspace.menu.open(workspace)
    assert workspace.menu.labels() == list(MENU_ITEMS)


def test_cm02_new_project_starting_state(workspace):
    """CM-02: new project -> Undo, Redo, Clean up Blocks disabled; Delete
    Block and Add Note enabled."""
    state = workspace.menu_state()
    expected = {"Undo": False, "Redo": False, "Clean up Blocks": False, "Delete": True, "Add Note": True}
    assert state == expected, f"Menu enabled/disabled state is wrong.\nExpected: {expected}\nActual:   {state}"


def test_cm03_escape_closes_menu(workspace):
    """CM-03: open the menu, press Escape -> it closes, nothing changes."""
    before = workspace.top_blocks()
    workspace.menu.open(workspace)
    workspace.page.keyboard.press("Escape")
    expect(workspace.menu.root).to_be_hidden(timeout=3000)
    assert workspace.top_blocks() == before


def test_cm04_click_elsewhere_closes_menu(workspace):
    """CM-04: open the menu, left-click somewhere else on the workspace ->
    it closes, and the click adds or changes nothing."""
    before, notes_before = workspace.top_blocks(), workspace.notes()
    workspace.menu.open(workspace)
    workspace.click_empty((0.4, 0.3))
    expect(workspace.menu.root).to_be_hidden(timeout=3000)
    assert workspace.top_blocks() == before
    assert workspace.notes() == notes_before


def test_cm05_second_right_click_moves_the_menu(workspace):
    """CM-05: right-click spot A, then spot B -> the menu at A closes, one
    opens at B, and there are never two menus."""
    spot_a, spot_b = (0.3, 0.75), (0.75, 0.3)
    workspace.menu.open(workspace, spot_a)
    ax, ay = workspace.point(spot_a)
    box = workspace.menu.box()
    assert abs(box["x"] - ax) < 40 and abs(box["y"] - ay) < 40, f"First menu isn't at spot A: {box}"

    # Right-click B without pressing Escape first (that's the point of the test).
    bx, by = workspace.point(spot_b)
    assert workspace.is_empty_at(bx, by)
    workspace.page.mouse.click(bx, by, button="right")
    expect(workspace.menu.visible_menus).to_have_count(1, timeout=3000)
    workspace.page.wait_for_timeout(300)
    expect(workspace.menu.visible_menus).to_have_count(1)
    box = workspace.menu.box()
    assert abs(box["x"] - bx) < 40 and abs(box["y"] - by) < 40, (
        f"The menu should be at spot B ({bx:.0f}, {by:.0f}), but it's at ({box['x']:.0f}, {box['y']:.0f})")
