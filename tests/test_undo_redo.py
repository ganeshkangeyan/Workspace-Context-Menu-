"""
Undo and Redo: from the workspace menu, the keyboard and the toolbar.
CM-06..CM-17 (TEST_CASES.md).

Blocks are dragged in from the product's own toolbox with the mouse, as a
user does (see WorkspacePage.drag_block_from_toolbox).
"""
import sys

import pytest

pytestmark = pytest.mark.undo_redo

SPOTS = [(0.5, 0.35), (0.6, 0.55), (0.45, 0.75)]


def _undo(ws):
    ws.use_menu("Undo")


def _redo(ws):
    ws.use_menu("Redo")


# --- Undo (menu) ------------------------------------------------------------

def test_cm06_undo_removes_the_added_block(workspace):
    """CM-06: drag a block in, then Undo -> the block is gone."""
    before = workspace.block_ids()
    new = workspace.drag_block_from_toolbox(SPOTS[0])
    _undo(workspace)
    workspace.wait_block_count(len(before))
    assert new["id"] not in workspace.block_ids(), "Undo didn't remove the added block"
    assert workspace.block_ids() == before


def test_cm07_undo_goes_newest_first(workspace):
    """CM-07: add 3 blocks, Undo 3 times -> removed one at a time, newest
    first."""
    added = [workspace.drag_block_from_toolbox(spot, nth=i)["id"] for i, spot in enumerate(SPOTS)]
    for i in range(3):
        _undo(workspace)
        ids = workspace.block_ids()
        assert added[2 - i] not in ids, f"Undo #{i + 1} didn't remove the newest block"
        assert all(a in ids for a in added[:2 - i]), f"Undo #{i + 1} removed an older block too"


def test_cm08_undo_disabled_when_everything_undone(workspace):
    """CM-08: undo until there's nothing left -> Undo is disabled."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    for _ in range(5):                       # a drag can be a few undo steps
        if not workspace.menu_state()["Undo"]:
            break
        _undo(workspace)
    assert workspace.menu_state()["Undo"] is False, "Undo is still enabled with nothing left to undo"
    assert workspace.block_count() == 1      # back to just "when started"


def test_cm09_undo_disabled_on_new_project(workspace):
    """CM-09: a new project with no changes -> Undo is disabled."""
    assert workspace.menu_state()["Undo"] is False


# --- Redo (menu) ------------------------------------------------------------

def test_cm10_redo_brings_back_the_undone_block(workspace):
    """CM-10: Undo, then Redo -> the same block is back in the same place."""
    new = workspace.drag_block_from_toolbox(SPOTS[0])
    _undo(workspace)
    assert workspace.menu_state()["Redo"] is True, "Redo should be enabled after an Undo"
    _redo(workspace)
    back = next((b for b in workspace.top_blocks() if b["id"] == new["id"]), None)
    assert back, "Redo didn't bring the block back"
    assert (back["type"], back["x"], back["y"]) == (new["type"], new["x"], new["y"])


def test_cm11_redo_disabled_when_nothing_undone(workspace):
    """CM-11: make a change, no Undo -> Redo is disabled."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    state = workspace.menu_state()
    assert state["Undo"] is True
    assert state["Redo"] is False


def test_cm12_new_change_after_undo_disables_redo(workspace):
    """CM-12: Undo, then make a new change -> Redo is disabled (the redo
    history is cleared)."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    _undo(workspace)
    assert workspace.menu_state()["Redo"] is True
    workspace.drag_block_from_toolbox(SPOTS[1], nth=1)
    assert workspace.menu_state()["Redo"] is False, "Redo is still enabled after a new change"


# --- Keyboard -----------------------------------------------------------------

def _keyboard_undo_redo(workspace, undo_keys, redo_keys):
    before = workspace.block_ids()
    new = workspace.drag_block_from_toolbox(SPOTS[0])
    workspace.focus_workspace()
    with_new = workspace.block_count()      # the new block can hold inputs (also blocks)
    workspace.press(undo_keys)
    workspace.wait_block_count(len(before))
    assert new["id"] not in workspace.block_ids(), f"{undo_keys} didn't undo"
    workspace.press(redo_keys)
    workspace.wait_block_count(with_new)
    assert new["id"] in workspace.block_ids(), f"{redo_keys} didn't redo"


def test_cm13_cm14_ctrl_z_and_ctrl_y(workspace):
    """CM-13: Ctrl+Z undoes the last change. CM-14: Ctrl+Y redoes it."""
    _keyboard_undo_redo(workspace, "Control+z", "Control+y")


@pytest.mark.skipif(sys.platform != "darwin", reason="Cmd shortcuts: Mac only")
def test_cm15_mac_cmd_z_and_cmd_shift_z(workspace):
    """CM-15: Cmd+Z / Cmd+Shift+Z on a Mac."""
    _keyboard_undo_redo(workspace, "Meta+z", "Meta+Shift+z")


# --- Toolbar ------------------------------------------------------------------

def test_cm16_toolbar_matches_menu(workspace):
    """CM-16: the toolbar Undo / Redo are enabled and disabled at the same
    times as the menu items -- new project, after a change, after an Undo."""
    def check(step):
        menu = workspace.menu_state()
        bar = workspace.toolbar.state()
        assert bar == {"Undo": menu["Undo"], "Redo": menu["Redo"]}, (
            f"{step}: toolbar {bar} doesn't match menu Undo={menu['Undo']} Redo={menu['Redo']}")

    check("New project")
    workspace.drag_block_from_toolbox(SPOTS[0])
    check("After adding a block")
    _undo(workspace)
    check("After Undo")


def test_cm17_toolbar_undo_redo_work(workspace):
    """CM-17: the toolbar buttons do the same as the menu items."""
    before = workspace.block_ids()
    new = workspace.drag_block_from_toolbox(SPOTS[0])
    with_new = workspace.block_count()      # the new block can hold inputs (also blocks)
    workspace.toolbar.click("Undo")
    workspace.wait_block_count(len(before))
    assert new["id"] not in workspace.block_ids(), "Toolbar Undo didn't remove the block"
    workspace.toolbar.click("Redo")
    workspace.wait_block_count(with_new)
    back = next((b for b in workspace.top_blocks() if b["id"] == new["id"]), None)
    assert back and (back["x"], back["y"]) == (new["x"], new["y"]), "Toolbar Redo didn't bring the block back"
