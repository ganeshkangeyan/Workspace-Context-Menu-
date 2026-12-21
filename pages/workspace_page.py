"""
Page objects for the Blocks workspace, its right-click (context) menu, the
toolbar Undo / Redo buttons, and notes.

Structure (confirmed live on V5 4.68, 2026-12-21):
  - Workspace:      .blocklySvg (the first one -- the toolbox flyout has its own)
  - Context menu:   .blocklyContextMenu, items .blocklyMenuItem (role=menuitem);
                    a disabled item has aria-disabled="true"
  - Workspace menu: Undo, Redo, Clean up Blocks, Delete Block(s), Add Note
  - Delete Blocks:  VEXcode's own popup .prompt_window "Delete all Blocks?"
                    with Cancel / OK -- only with 2+ blocks; 1 block is
                    deleted straight away
  - Toolbar:        button.tool_edit with caption "Undo" / "Redo"; enabled =
                    has the class "active" (disabled ones only get opacity 0.5
                    and pointer-events none -- no disabled / aria-disabled)
  - Note:           a Blockly workspace comment -- g.blocklyComment with a
                    textarea.blocklyCommentTextarea ("Say something..."), an
                    X (.blocklyCommentDeleteIcon) that deletes it, and a 6x6 px
                    resize handle (.blocklyResizeSE) in the bottom-right corner.
                    Its own right-click menu has one item, "Remove Note".

How things are done, and why:
  - Blocks are added the way a user does: dragged with the mouse from the
    toolbox onto the workspace. (Creating them through Blockly's API skips
    the undo history the app records for a real drag.)
  - Menu items, toolbar buttons and shortcuts are used like a user does.
  - What happened is read back from Blockly itself (Blockly.getMainWorkspace():
    the top-level blocks, their positions, the notes), which is exact and
    doesn't depend on how the blocks are drawn.
  - Waits are for a condition (wait_until), not a fixed time, wherever the
    test checks a result.
"""
import json
import re
import time

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from sites import SiteConfig

# Where to right-click for the workspace menu: a spot that's empty in a new
# project (the "when started" block sits at the top left). Fractions of the
# workspace's visible size.
EMPTY_SPOT = (0.85, 0.9)


def wait_until(check, timeout: float = 5.0, interval: float = 0.1, message: str = ""):
    """Call `check()` until it returns something truthy, or fail after
    `timeout` seconds. Returns that value. Used instead of fixed sleeps, so a
    slow machine waits longer instead of failing."""
    end = time.monotonic() + timeout
    last = None
    while True:
        last = check()
        if last:
            return last
        if time.monotonic() > end:
            raise AssertionError(message or f"Timed out after {timeout}s waiting for a condition (last value: {last!r})")
        time.sleep(interval)


class WorkspaceMenu(BasePage):
    """The right-click menu (workspace or note)."""

    @property
    def root(self):
        return self.page.locator(".blocklyContextMenu")

    @property
    def visible_menus(self):
        return self.page.locator(".blocklyContextMenu:visible")

    @property
    def menu_items(self):
        return self.root.locator(".blocklyMenuItem")

    def item(self, label: str):
        """`label` matches the start of the item's text, so "Delete Block"
        finds both "Delete Block" and "Delete Blocks"."""
        return self.menu_items.filter(has_text=re.compile(rf"^\s*{re.escape(label)}")).first

    def open(self, workspace: "WorkspacePage", spot=EMPTY_SPOT):
        workspace.right_click(spot)
        expect(self.root).to_be_visible(timeout=5000)
        return self

    def close(self):
        self.page.keyboard.press("Escape")
        expect(self.root).to_be_hidden(timeout=5000)

    def box(self) -> dict:
        return self.visible_menus.first.bounding_box()

    def items(self) -> list:
        """[{label, enabled}, ...] in menu order."""
        return self.page.evaluate("""() => [...document.querySelectorAll('.blocklyContextMenu .blocklyMenuItem')]
            .filter(i => i.offsetParent !== null)
            .map(i => ({label: i.innerText.trim(), enabled: i.getAttribute('aria-disabled') !== 'true'}))""")

    def labels(self) -> list:
        return [i["label"] for i in self.items()]

    def state(self) -> dict:
        """{label: enabled} -- with "Delete Block"/"Delete Blocks" under the
        key "Delete", so tests don't depend on the block count wording."""
        return {("Delete" if i["label"].startswith("Delete") else i["label"]): i["enabled"] for i in self.items()}

    def is_enabled(self, label: str) -> bool:
        return self.item(label).get_attribute("aria-disabled") != "true"

    def choose(self, label: str):
        item = self.item(label)
        assert self.is_enabled(label), f"'{label}' is disabled in the menu"
        self.highlight_and_click(item, pause_ms=200)
        expect(self.root).to_be_hidden(timeout=5000)
        self.page.wait_for_timeout(300)   # let Blockly finish its events/animation


class Toolbar(BasePage):
    """The toolbar's Undo / Redo buttons."""

    def button(self, caption: str):
        return self.page.locator("button.tool_edit").filter(
            has=self.page.locator(".icon_caption", has_text=re.compile(rf"^\s*{caption}\s*$", re.I)))

    def is_enabled(self, caption: str) -> bool:
        return "active" in (self.button(caption).get_attribute("class") or "").split()

    def state(self) -> dict:
        return {"Undo": self.is_enabled("Undo"), "Redo": self.is_enabled("Redo")}

    def click(self, caption: str):
        assert self.is_enabled(caption), f"Toolbar {caption} is disabled"
        self.highlight_and_click(self.button(caption), pause_ms=200)
        self.page.wait_for_timeout(300)


class DeleteAllDialog(BasePage):
    """'Delete all Blocks?' -- Cancel / OK (VEXcode's own popup)."""
    MESSAGE = "Delete all Blocks?"

    @property
    def root(self):
        return self.page.locator(".prompt_window", has_text=self.MESSAGE)

    @property
    def ok_button(self):
        return self.root.get_by_role("button", name="OK", exact=True)

    @property
    def cancel_button(self):
        # Two "Cancel" buttons exist (a hidden close control + the real one);
        # the visible one in the button row is the user's.
        return self.root.locator(".controls").get_by_role("button", name="Cancel", exact=True)

    def expect_visible(self):
        expect(self.root).to_be_visible(timeout=5000)

    def ok(self):
        self.ok_button.click()
        expect(self.root).to_be_hidden(timeout=5000)

    def cancel(self):
        self.cancel_button.click()
        expect(self.root).to_be_hidden(timeout=5000)


class Note(BasePage):
    """One note (Blockly workspace comment), found by its Blockly id."""

    def __init__(self, page: Page, note_id: str):
        super().__init__(page)
        self.id = note_id
        # Notes have no id in the DOM: tag the note's <g> so a locator finds it.
        page.evaluate("""(id) => Blockly.getMainWorkspace().getCommentById(id)
            .getSvgRoot().setAttribute('data-qa-note', id)""", note_id)

    @property
    def root(self):
        return self.page.locator(f"g.blocklyComment[data-qa-note={json.dumps(self.id)}]")

    @property
    def textarea(self):
        return self.root.locator("textarea.blocklyCommentTextarea")

    @property
    def delete_icon(self):
        return self.root.locator(".blocklyCommentDeleteIcon")

    @property
    def resize_handle(self):
        return self.root.locator(".blocklyResizeSE")

    def box(self) -> dict:
        return self.root.locator("rect.blocklyCommentRect").first.bounding_box()

    def data(self) -> dict:
        """{id, text, x, y, width, height} from Blockly, or None if gone."""
        return next((n for n in WorkspacePage.read_notes(self.page) if n["id"] == self.id), None)

    def type_text(self, text: str, replace: bool = False):
        """Click into the note and type, then click the empty workspace so
        the note commits the change (Blockly records it on leaving).
        The note is selected first: on a note that isn't selected, a
        transparent layer (rect.blocklyCommentTarget) takes the first click."""
        self.select()
        self.textarea.click()
        expect(self.textarea).to_be_focused(timeout=3000)
        if replace:
            self.textarea.press("Control+a")
        else:
            self.textarea.press("End")
        self.textarea.press_sequentially(text)
        self._leave()

    def _leave(self):
        self.page.mouse.click(5, 300)   # left edge = toolbox category bar, harmless
        self.page.wait_for_timeout(300)

    def _drag(self, sx, sy, dx, dy):
        self.page.mouse.move(sx, sy)
        self.page.mouse.down()
        self.page.mouse.move(sx + dx, sy + dy, steps=12)
        self.page.mouse.up()
        self.page.wait_for_timeout(300)

    def drag_by(self, dx: float, dy: float):
        """Drag the note by its top bar."""
        b = self.box()
        self._drag(b["x"] + b["width"] / 2, b["y"] + 4, dx, dy)

    def resize_by(self, dx: float, dy: float):
        """Drag the bottom-right resize handle (at its exact centre -- it's
        only 6x6 px)."""
        h = self.resize_handle.bounding_box()
        self._drag(h["x"] + h["width"] / 2, h["y"] + h["height"] / 2, dx, dy)

    def select(self):
        """Click the top bar, which selects the note and shows its X."""
        b = self.box()
        self.page.mouse.click(b["x"] + b["width"] / 2, b["y"] + 4)
        self.page.wait_for_timeout(200)

    def click_x(self):
        self.select()
        self.delete_icon.click()

    def open_menu(self, menu: WorkspaceMenu):
        """Right-click the note's top bar."""
        self.page.keyboard.press("Escape")
        b = self.box()
        self.page.mouse.click(b["x"] + b["width"] / 2, b["y"] + 4, button="right")
        expect(menu.root).to_be_visible(timeout=5000)


class WorkspacePage(BasePage):
    def __init__(self, page: Page, site: SiteConfig):
        super().__init__(page)
        self.site = site
        self.menu = WorkspaceMenu(page)
        self.toolbar = Toolbar(page)
        self.delete_dialog = DeleteAllDialog(page)

    # --- Loading ---------------------------------------------------------
    def close_startup_whats_new(self):
        """Wait for the What's New popup a fresh browser always gets and let
        the auto-close handler shut it before the test starts -- it can
        appear many seconds after the app looks ready and, closed mid-test,
        it also closes an open menu. VEXcode writes "<product>version" to
        local storage the moment it shows it (same as the Tools suite)."""
        try:
            self.page.wait_for_function(
                "() => Object.keys(localStorage).some(k => /version$/i.test(k))", timeout=30000)
        except Exception:
            return
        expect(self.whats_new_popup).to_be_hidden(timeout=15000)
        self.page.wait_for_timeout(500)

    def wait_for_blockly(self):
        self.page.wait_for_function("() => window.Blockly && Blockly.getMainWorkspace()", timeout=30000)

    # --- The workspace ---------------------------------------------------
    @property
    def svg(self):
        return self.page.locator(".blocklySvg").first

    def point(self, spot) -> tuple:
        """Page coordinates of a spot given as fractions of the visible
        workspace -- (0, 0) top left, (1, 1) bottom right. The toolbox flyout
        covers the workspace's left part, so x starts after it."""
        ws, fly = self.svg.bounding_box(), self.page.locator(".blocklyFlyout").first.bounding_box()
        left = max(ws["x"], fly["x"] + fly["width"]) + 20
        right = ws["x"] + ws["width"] - 80    # keep clear of the zoom buttons
        top, bottom = ws["y"] + 20, ws["y"] + ws["height"] - 40
        return left + (right - left) * spot[0], top + (bottom - top) * spot[1]

    def is_empty_at(self, x: float, y: float) -> bool:
        """True if (x, y) is bare workspace -- not a block, note or button --
        so a right-click there opens the workspace menu, not another one."""
        return self.page.evaluate("""([x, y]) => {
            const el = document.elementFromPoint(x, y);
            return !!el && !el.closest('.blocklyDraggable, .blocklyZoom, .blocklyScrollbarHandle, .blocklyFlyout')
                   && !!el.closest('.blocklySvg');
        }""", [x, y])

    def right_click(self, spot=EMPTY_SPOT):
        self.page.keyboard.press("Escape")   # close any menu left open
        x, y = self.point(spot)
        assert self.is_empty_at(x, y), (
            f"Test setup: spot {spot} ({x:.0f}, {y:.0f}) isn't empty workspace -- pick another spot")
        self.page.mouse.click(x, y, button="right")

    def click_empty(self, spot=EMPTY_SPOT):
        x, y = self.point(spot)
        self.page.mouse.click(x, y)
        self.page.wait_for_timeout(200)

    # --- Reading what's there (from Blockly) ------------------------------
    def top_blocks(self) -> list:
        """Every top-level block (a block not attached under another), top to
        bottom: [{id, type, x, y, size}] -- size = blocks in its stack."""
        return self.page.evaluate("""() => Blockly.getMainWorkspace().getTopBlocks(true).map(b => {
            const p = b.getRelativeToSurfaceXY();
            return {id: b.id, type: b.type, x: Math.round(p.x), y: Math.round(p.y),
                    size: b.getDescendants(false).length};
        })""")

    def positions(self) -> dict:
        return {b["id"]: (b["x"], b["y"]) for b in self.top_blocks()}

    def block_count(self) -> int:
        return self.page.evaluate("() => Blockly.getMainWorkspace().getAllBlocks(false).length")

    def block_ids(self) -> set:
        return set(self.page.evaluate("() => Blockly.getMainWorkspace().getAllBlocks(false).map(b => b.id)"))

    @staticmethod
    def read_notes(page: Page) -> list:
        """[{id, text, x, y, width, height}] for each note on the workspace."""
        return page.evaluate("""() => {
            const ws = Blockly.getMainWorkspace();
            return ws.getTopComments(false).map(c => {
                const p = c.getRelativeToSurfaceXY();
                const s = c.getHeightWidth();
                return {id: c.id, text: c.getContent(),
                        x: Math.round(p.x), y: Math.round(p.y),
                        width: Math.round(s.width), height: Math.round(s.height)};
            });
        }""")

    def notes(self) -> list:
        return self.read_notes(self.page)

    def note_count(self) -> int:
        return len(self.notes())

    def hat(self):
        """The 'when started' block of a new project (any top-level block
        with no previous connection -- the event "hat")."""
        return self.page.evaluate("""() => {
            const b = Blockly.getMainWorkspace().getTopBlocks(true).find(b => !b.previousConnection);
            return b ? {id: b.id, type: b.type} : null;
        }""")

    def block_locator(self, block_id: str):
        return self.page.locator(f'.blocklyWorkspace > .blocklyBlockCanvas [data-id={json.dumps(block_id)}]').first

    # --- Waiting for a result ---------------------------------------------
    def wait_block_count(self, n: int, timeout: float = 5.0):
        wait_until(lambda: self.block_count() == n, timeout,
                   message=f"Expected {n} block(s), found {self.block_count()}")

    def wait_note_count(self, n: int, timeout: float = 5.0):
        wait_until(lambda: self.note_count() == n, timeout,
                   message=f"Expected {n} note(s), found {self.note_count()}")

    # --- Changing things the way a user does ------------------------------
    def _toolbox_blocks(self) -> list:
        """Stack blocks (with a top notch, so they can go under 'when
        started') currently visible in the toolbox flyout, top to bottom:
        [{type, x, y}] -- page coordinates of a safe spot to grab."""
        return self.page.evaluate("""() => {
            const fly = Blockly.getMainWorkspace().getFlyout();
            const area = document.querySelector('.blocklyFlyout').getBoundingClientRect();
            return fly.getWorkspace().getTopBlocks(true)
                .filter(b => b.previousConnection && !b.outputConnection)
                .map(b => ({type: b.type, r: b.getSvgRoot().getBoundingClientRect()}))
                .filter(o => o.r.top >= area.top && o.r.bottom <= area.bottom && o.r.width > 0)
                .map(o => ({type: o.type, x: o.r.left + 8, y: o.r.top + Math.min(12, o.r.height / 2)}));
        }""")

    def drag_block_from_toolbox(self, spot, nth: int = 0) -> dict:
        """Drag the `nth` visible stack block from the toolbox to `spot` on
        the workspace, with the mouse. Returns the new top-level block."""
        before = {b["id"] for b in self.top_blocks()}
        candidates = self._toolbox_blocks()
        assert candidates, "No draggable block visible in the toolbox"
        src = candidates[nth % len(candidates)]
        x, y = self.point(spot)
        self.page.mouse.move(src["x"], src["y"])
        self.page.mouse.down()
        self.page.mouse.move(src["x"] + 40, src["y"] + 10, steps=5)
        self.page.mouse.move(x, y, steps=15)
        self.page.mouse.up()
        new = wait_until(lambda: [b for b in self.top_blocks() if b["id"] not in before], 5,
                         message=f"Dragging {src['type']!r} from the toolbox didn't add a block")
        self.page.wait_for_timeout(300)
        return next(b for b in self.top_blocks() if b["id"] == new[0]["id"])

    def drag_block_to(self, block_id: str, spot):
        """Drag a workspace block (by a spot just inside its top-left
        corner) to `spot`."""
        r = self.block_locator(block_id).bounding_box()
        sx, sy = r["x"] + 8, r["y"] + 8
        x, y = self.point(spot)
        self.page.mouse.move(sx, sy)
        self.page.mouse.down()
        self.page.mouse.move(sx + 30, sy + 10, steps=5)
        self.page.mouse.move(x, y, steps=15)
        self.page.mouse.up()
        self.page.wait_for_timeout(500)

    def attach_under(self, block_id: str, target_id: str):
        """Drag a block so it snaps under the last block of `target_id`'s
        stack (like a user dropping it just below)."""
        r = self.block_locator(block_id).bounding_box()
        sx, sy = r["x"] + 8, r["y"] + 8
        tail = self.page.evaluate("""(id) => {
            let b = Blockly.getMainWorkspace().getBlockById(id);
            while (b.getNextBlock()) b = b.getNextBlock();
            return b.id;
        }""", target_id)
        t = self.block_locator(tail).bounding_box()
        tx, ty = t["x"] + 8, t["y"] + t["height"] + 6
        self.page.mouse.move(sx, sy)
        self.page.mouse.down()
        self.page.mouse.move(sx + 30, sy + 10, steps=5)
        self.page.mouse.move(tx, ty, steps=20)
        self.page.mouse.up()
        wait_until(lambda: self.is_attached(block_id), 5, message="The block didn't snap into the stack")
        self.page.wait_for_timeout(300)

    def is_attached(self, block_id: str) -> bool:
        return self.page.evaluate("(id) => !!Blockly.getMainWorkspace().getBlockById(id).getParent()", block_id)

    def next_of(self, block_id: str):
        return self.page.evaluate("""(id) => { const n = Blockly.getMainWorkspace().getBlockById(id).getNextBlock();
            return n ? n.id : null; }""", block_id)

    # --- Using the workspace menu -----------------------------------------
    def menu_state(self, spot=EMPTY_SPOT) -> dict:
        """Open the workspace menu, read {item: enabled}, close it."""
        self.menu.open(self, spot)
        state = self.menu.state()
        self.menu.close()
        return state

    def use_menu(self, label: str, spot=EMPTY_SPOT):
        self.menu.open(self, spot)
        self.menu.choose(label)

    def delete_all_blocks(self):
        """Workspace menu > Delete Blocks > OK (2+ blocks), or Delete Block
        (1 block, no popup)."""
        many = self.block_count() > 1
        self.use_menu("Delete Block")
        if many:
            self.delete_dialog.expect_visible()
            self.delete_dialog.ok()
        self.wait_block_count(0)

    def add_note(self, spot=EMPTY_SPOT) -> Note:
        before = {n["id"] for n in self.notes()}
        self.use_menu("Add Note", spot)
        new = wait_until(lambda: [n for n in self.notes() if n["id"] not in before], 5,
                         message="Add Note didn't add a note")
        return Note(self.page, new[0]["id"])

    # --- Keyboard ---------------------------------------------------------
    def focus_workspace(self):
        self.page.keyboard.press("Escape")
        self.click_empty()

    def press(self, keys: str):
        self.page.keyboard.press(keys)
        self.page.wait_for_timeout(300)
