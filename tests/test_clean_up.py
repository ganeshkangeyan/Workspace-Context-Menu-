"""
Clean up Blocks. CM-18..CM-23 (TEST_CASES.md).

Rule (live V5 4.68): Clean up Blocks is enabled whenever there are 2 or
more separate stacks -- even right after a Clean up, which lines them up but
doesn't join them. It's disabled with an empty workspace or a single
block/stack (wherever that stack is).
"""
import pytest

pytestmark = pytest.mark.clean_up

SCATTER = [(0.75, 0.2), (0.3, 0.8), (0.65, 0.65)]


def _clean_up_enabled(ws) -> bool:
    return ws.menu_state()["Clean up Blocks"]


def test_cm18_disabled_on_empty_workspace(workspace):
    """CM-18."""
    workspace.delete_all_blocks()
    assert _clean_up_enabled(workspace) is False


def test_cm19_disabled_with_one_block_or_one_stack(workspace):
    """CM-19: only "when started"; then a stack of 2 under it; then that
    stack moved to a random spot -> always disabled."""
    assert _clean_up_enabled(workspace) is False, "Enabled with only 'when started'"
    hat = workspace.hat()["id"]
    new = workspace.drag_block_from_toolbox(SCATTER[0])
    workspace.attach_under(new["id"], hat)
    assert len(workspace.top_blocks()) == 1
    assert _clean_up_enabled(workspace) is False, "Enabled with one stack"
    workspace.drag_block_to(hat, (0.6, 0.6))
    assert len(workspace.top_blocks()) == 1
    assert _clean_up_enabled(workspace) is False, "Enabled after moving the only stack"


def test_cm20_lines_blocks_up_in_one_column_in_order(workspace):
    """CM-20: scattered blocks -> one column at the left, same top-to-bottom
    order as before, no overlaps, nothing added or lost."""
    for i, spot in enumerate(SCATTER):
        workspace.drag_block_from_toolbox(spot, nth=i)
    ids_before = workspace.block_ids()
    order_before = [b["id"] for b in sorted(workspace.top_blocks(), key=lambda b: (b["y"], b["x"]))]

    workspace.use_menu("Clean up Blocks")

    after = workspace.top_blocks()
    assert workspace.block_ids() == ids_before, "Clean up added or deleted blocks"
    xs = {b["x"] for b in after}
    assert len(xs) == 1, f"Not lined up in one column: x positions {sorted(xs)}"
    order_after = [b["id"] for b in sorted(after, key=lambda b: b["y"])]
    assert order_after == order_before, "Clean up changed the top-to-bottom order"
    boxes = sorted((workspace.block_locator(b["id"]).bounding_box() for b in after), key=lambda r: r["y"])
    for upper, lower in zip(boxes, boxes[1:]):
        assert upper["y"] + upper["height"] <= lower["y"] + 1, "Two blocks overlap after Clean up"


def test_cm21_stack_stays_joined(workspace):
    """CM-21: a stack of 2 joined blocks plus 1 loose block -> after Clean
    up the stack moved as one unit and is still joined."""
    hat = workspace.hat()["id"]
    child = workspace.drag_block_from_toolbox(SCATTER[0])
    workspace.attach_under(child["id"], hat)
    workspace.drag_block_from_toolbox(SCATTER[1], nth=1)
    workspace.drag_block_to(hat, (0.5, 0.5))          # move the stack off the top-left

    workspace.use_menu("Clean up Blocks")

    assert workspace.next_of(hat) == child["id"], "Clean up split the stack"
    top = {b["id"] for b in workspace.top_blocks()}
    assert hat in top and child["id"] not in top, "The stack's 2nd block is on its own after Clean up"


def test_cm22_still_enabled_after_clean_up(workspace):
    """CM-22: Clean up lines loose blocks up but they're still separate, so
    the item stays enabled. (Old Testpad line 35 said disabled.)"""
    workspace.drag_block_from_toolbox(SCATTER[0])
    workspace.drag_block_from_toolbox(SCATTER[1], nth=1)
    workspace.use_menu("Clean up Blocks")
    assert _clean_up_enabled(workspace) is True


def test_cm23_one_undo_restores_positions(workspace):
    """CM-23: Clean up, then a single Undo -> every block is back where it
    was."""
    workspace.drag_block_from_toolbox(SCATTER[0])
    workspace.drag_block_from_toolbox(SCATTER[1], nth=1)
    before = workspace.positions()
    workspace.use_menu("Clean up Blocks")
    assert workspace.positions() != before, "Clean up moved nothing"
    workspace.use_menu("Undo")
    assert workspace.positions() == before, "One Undo didn't put every block back"
