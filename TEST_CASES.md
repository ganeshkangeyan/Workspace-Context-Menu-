# Workspace context menu — test cases

Scope: the right-click menu on an **empty spot of the Blocks workspace** (Undo, Redo, Clean up Blocks, Delete Block(s), Add Note), plus a note's own menu. The block right-click menu will be covered next, in a separate set.

- **Cases:** CM-01 to CM-46, plus CM-43a.
- **Left out on purpose:** CM-31 to CM-34 (the keyboard and accessibility checks of the "Delete all Blocks?" popup).
- **Products:** the same tests run on all five (V5, 123, GO, EXP, IQ). The expected results were confirmed live on V5 4.68.0.0 (2026-12-21).

## How each test checks the result

1. **Set up:** blocks are dragged in from the product's own toolbox with the mouse, like a user.
2. **Act:** a real right-click on a spot that is checked to be empty workspace, then a click on the menu item. Keyboard tests use real keys, and toolbar tests use the real buttons.
3. **Verify** two things:
   - what the user **sees**: the menu text, whether each item is enabled (`aria-disabled`), and whether the popup is shown;
   - what **happened** in the project: Blockly's blocks, their positions and stacks, and the notes' text, size and position.

## How a test fails

| Outcome | What it means |
|---|---|
| **Failed** | The app behaved wrongly. The message says what was expected and what actually happened. The HTML report has a screenshot, and `test-results/` has a Playwright trace (open it with `playwright show-trace`). |
| **Error** | The setup broke: the page didn't load, or a spot wasn't empty. This is not an app bug. |
| **xfailed** | A known VEX bug (CM-36, CM-40, CM-43a) that is still there. When VEX fixes it, the test reports **XPASS(strict)** and fails the run, so you know to remove the marker. |

## Cases

| ID | Test | Check |
|---|---|---|
| CM-01 | test_menu.py | The menu shows Undo, Redo, Clean up Blocks, Delete Block, Add Note, in that order |
| CM-02 | test_menu.py | New project: Undo, Redo and Clean up are disabled; Delete Block and Add Note are enabled |
| CM-03 | test_menu.py | Escape closes the menu, and nothing changes |
| CM-04 | test_menu.py | Clicking elsewhere on the workspace closes the menu, and nothing changes |
| CM-05 | test_menu.py | Right-clicking a 2nd spot closes the 1st menu and opens one at the 2nd spot; there are never 2 menus |
| CM-06 | test_undo_redo.py | Undo removes a block that was just added |
| CM-07 | test_undo_redo.py | 3 blocks, 3 Undos: they're removed newest first |
| CM-08 | test_undo_redo.py | When everything has been undone, Undo is disabled |
| CM-09 | test_undo_redo.py | New project: Undo is disabled |
| CM-10 | test_undo_redo.py | Redo brings the same block back, in the same place |
| CM-11 | test_undo_redo.py | Before any Undo, Redo is disabled |
| CM-12 | test_undo_redo.py | Undo, then a new change: Redo is disabled |
| CM-13/14 | test_undo_redo.py | Ctrl+Z undoes and Ctrl+Y redoes |
| CM-15 | test_undo_redo.py | Mac: Cmd+Z / Cmd+Shift+Z (skipped on Windows and Linux) |
| CM-16 | test_undo_redo.py | The toolbar Undo/Redo enabled state matches the menu at every step |
| CM-17 | test_undo_redo.py | The toolbar Undo/Redo buttons do the same as the menu items |
| CM-18 | test_clean_up.py | Empty workspace: Clean up is disabled |
| CM-19 | test_clean_up.py | 1 block or 1 stack, wherever it is: Clean up is disabled |
| CM-20 | test_clean_up.py | Scattered blocks end up in one column, in the same top-to-bottom order, with no overlaps and nothing lost |
| CM-21 | test_clean_up.py | A stack of joined blocks moves as one unit and stays joined |
| CM-22 | test_clean_up.py | Right after a Clean up (2+ stacks), Clean up is still enabled |
| CM-23 | test_clean_up.py | One Undo puts every block back where it was |
| CM-24 | test_delete_blocks.py | Empty workspace: the item reads "Delete Blocks" and is disabled |
| CM-25 | test_delete_blocks.py | 1 block: "Delete Block" deletes it straight away, with no popup |
| CM-26 | test_delete_blocks.py | 2+ blocks: a "Delete all Blocks?" popup with Cancel and OK |
| CM-27 | test_delete_blocks.py | Cancel deletes nothing |
| CM-28 | test_delete_blocks.py | OK deletes every block |
| CM-29 | test_delete_blocks.py | One Undo brings every block back, in the same places |
| CM-30 | test_delete_blocks.py | Delete all keeps the notes (live behaviour; confirm with VEX) |
| CM-35 | test_notes.py | Add Note puts the note where you right-clicked |
| CM-36 | test_notes.py | The starting text is only a placeholder — **xfail: known bug** |
| CM-37 | test_notes.py | Typed text is kept |
| CM-38 | test_notes.py | Dragging the top bar moves the note by the same distance |
| CM-39 | test_notes.py | Dragging the corner makes the note bigger |
| CM-40 | test_notes.py | The resize handle is at least 24×24 px — **xfail: known bug (6×6)** |
| CM-41 | test_notes.py | X deletes the note |
| CM-42 | test_notes.py | X, then Undo: the note comes back with the same text and size |
| CM-43 | test_notes.py | Delete a note, then Add Note: default size and default text, none of the old text |
| CM-43a | test_notes.py | Type into a new note, then Undo twice: the 1st Undo removes the text, the 2nd removes the note — **xfail: known bug** (Add Note records an extra undo step; that Undo jumps the note to the top-left corner, so it takes 3 Undos) |
| CM-44 | test_notes.py | With 3 notes, editing, moving or deleting one doesn't change the others |
| CM-45 | test_notes.py | A note's right-click menu has only "Remove Note" |
| CM-46 | test_notes.py | Remove Note, then Undo: the note comes back with its text |

## Manual only

- iPad or tablet: long-press instead of right-click.
- Whether a cleaned-up layout "looks tidy". The test checks for one column, no overlaps and nothing lost.
- Clicking into the text of a note that isn't selected: the first click only selects the note (an invisible layer, `rect.blocklyCommentTarget`, takes it), and typing can still go into the note that had the cursor before. This was seen once by hand on 2026-12-21, and is probably worth raising with VEX. The tests select the note first, so they don't hit it.
