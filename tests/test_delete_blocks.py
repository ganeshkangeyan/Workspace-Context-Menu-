"""
Delete Block(s) from the workspace menu. CM-24..CM-30 (TEST_CASES.md).

Live V5 4.68: with exactly 1 block the item reads "Delete Block" and deletes
straight away; with 2+ it reads "Delete Blocks" and asks "Delete all
Blocks?" (Cancel / OK).
"""
import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.delete_blocks

SPOTS = [(0.6, 0.5), (0.4, 0.7)]


def _delete_item(ws) -> dict:
    ws.menu.open(ws)
    item = next(i for i in ws.menu.items() if i["label"].startswith("Delete"))
    ws.menu.close()
    return item


def test_cm24_empty_workspace_delete_disabled(workspace):
    """CM-24: empty workspace -> "Delete Blocks", disabled."""
    workspace.delete_all_blocks()
    assert _delete_item(workspace) == {"label": "Delete Blocks", "enabled": False}


def test_cm25_one_block_deleted_without_confirmation(workspace):
    """CM-25: exactly 1 block ("when started") -> "Delete Block" deletes it
    straight away, no popup."""
    assert workspace.block_count() == 1
    assert _delete_item(workspace) == {"label": "Delete Block", "enabled": True}
    workspace.use_menu("Delete Block")
    workspace.wait_block_count(0)          # positive signal first ...
    expect(workspace.delete_dialog.root).to_be_hidden()   # ... then: no popup


def test_cm26_two_or_more_blocks_ask_for_confirmation(workspace):
    """CM-26: 2+ blocks -> "Delete all Blocks?" with Cancel and OK."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    assert _delete_item(workspace)["label"] == "Delete Blocks"
    workspace.use_menu("Delete Block")
    workspace.delete_dialog.expect_visible()
    expect(workspace.delete_dialog.ok_button).to_be_visible()
    expect(workspace.delete_dialog.cancel_button).to_be_visible()


def test_cm27_cancel_deletes_nothing(workspace):
    """CM-27."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    workspace.drag_block_from_toolbox(SPOTS[1], nth=1)
    before = workspace.block_ids()
    workspace.use_menu("Delete Block")
    workspace.delete_dialog.expect_visible()
    workspace.delete_dialog.cancel()
    assert workspace.block_ids() == before


def test_cm28_ok_deletes_every_block(workspace):
    """CM-28."""
    workspace.drag_block_from_toolbox(SPOTS[0])
    workspace.drag_block_from_toolbox(SPOTS[1], nth=1)
    workspace.use_menu("Delete Block")
    workspace.delete_dialog.expect_visible()
    workspace.delete_dialog.ok()
    workspace.wait_block_count(0)


def test_cm29_one_undo_brings_every_block_back(workspace):
    """CM-29: Delete all, then one Undo -> same blocks, same places. (Old
    Testpad line 60 said Redo.)"""
    workspace.drag_block_from_toolbox(SPOTS[0])
    workspace.drag_block_from_toolbox(SPOTS[1], nth=1)
    ids, positions = workspace.block_ids(), workspace.positions()
    workspace.delete_all_blocks()
    workspace.use_menu("Undo")
    workspace.wait_block_count(len(ids))
    assert workspace.block_ids() == ids
    assert workspace.positions() == positions


def test_cm30_delete_all_keeps_notes(workspace):
    """CM-30: Delete all Blocks removes blocks only -- notes stay. (Live
    behaviour; confirm with VEX that it's intended.)"""
    workspace.drag_block_from_toolbox(SPOTS[0])
    workspace.add_note((0.8, 0.3))
    workspace.delete_all_blocks()
    assert workspace.note_count() == 1, "Delete all Blocks also deleted the note"
