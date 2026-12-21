"""
Add Note, and a note's own menu. CM-35..CM-46 and CM-43a (TEST_CASES.md).

A note is a yellow box with "Say something..." to start with, an X at the
top right that deletes it, and a resize corner at the bottom right.
"""
import pytest

pytestmark = pytest.mark.notes

TEXT = "QA note 123"
SPOT = (0.5, 0.4)


def test_cm35_add_note_appears_where_right_clicked(workspace):
    """CM-35."""
    assert workspace.notes() == []
    note = workspace.add_note(SPOT)
    x, y = workspace.point(SPOT)
    box = note.box()
    assert abs(box["x"] - x) < 30 and abs(box["y"] - y) < 30, (
        f"Note is at ({box['x']:.0f}, {box['y']:.0f}), right-click was at ({x:.0f}, {y:.0f})")


@pytest.mark.xfail(strict=True, reason="Known issue (raise with VEX): 'Say something...' is real text, not a placeholder")
def test_cm36_starting_text_is_a_placeholder(workspace):
    """CM-36: a new note's text box should be empty, with "Say
    something..." only as a placeholder."""
    note = workspace.add_note(SPOT)
    assert note.textarea.input_value() == "", f"Note starts with real text: {note.textarea.input_value()!r}"
    assert note.textarea.get_attribute("placeholder")


def test_cm37_typed_text_is_kept(workspace):
    """CM-37."""
    note = workspace.add_note(SPOT)
    note.type_text(TEXT, replace=True)
    assert note.data()["text"] == TEXT


def test_cm38_note_can_be_dragged(workspace):
    """CM-38: drag the top bar by (+200, +150)."""
    note = workspace.add_note((0.3, 0.3))
    before = note.box()
    note.drag_by(200, 150)
    after = note.box()
    assert abs(after["x"] - before["x"] - 200) < 10 and abs(after["y"] - before["y"] - 150) < 10, (
        f"Note moved by ({after['x'] - before['x']:.0f}, {after['y'] - before['y']:.0f}), expected (200, 150)")


def test_cm39_corner_resizes_the_note(workspace):
    """CM-39: drag the bottom-right corner by (+120, +100)."""
    note = workspace.add_note((0.3, 0.3))
    before = note.box()
    note.resize_by(120, 100)
    after = note.box()
    assert after["width"] > before["width"] + 60 and after["height"] > before["height"] + 50, (
        f"Note didn't grow: {before['width']:.0f}x{before['height']:.0f} -> {after['width']:.0f}x{after['height']:.0f}")


@pytest.mark.xfail(strict=True, reason="Known issue (raise with VEX): resize handle is 6x6 px, below the 24x24 px minimum")
def test_cm40_resize_handle_is_big_enough(workspace):
    """CM-40: WCAG 2.5.8 minimum target size, 24x24 CSS px."""
    note = workspace.add_note(SPOT)
    h = note.resize_handle.bounding_box()
    assert h["width"] >= 24 and h["height"] >= 24, f"Resize handle is {h['width']:.0f}x{h['height']:.0f} px"


def test_cm41_x_deletes_the_note(workspace):
    """CM-41."""
    workspace.add_note(SPOT).click_x()
    workspace.wait_note_count(0)


def test_cm42_undo_brings_back_deleted_note(workspace):
    """CM-42: type and resize, X, then Undo -> same text and size."""
    note = workspace.add_note((0.3, 0.3))
    note.type_text(TEXT, replace=True)
    note.resize_by(80, 60)
    before = note.data()
    note.click_x()
    workspace.wait_note_count(0)
    workspace.use_menu("Undo")
    workspace.wait_note_count(1)
    back = workspace.notes()[0]
    assert back["text"] == before["text"], "Text changed after Undo"
    assert (back["width"], back["height"]) == (before["width"], before["height"]), "Size changed after Undo"


def test_cm43_new_note_after_delete_is_default(workspace):
    """CM-43: type and resize a note, delete it, Add Note again -> default
    size and default text, none of the old text."""
    first = workspace.add_note(SPOT)
    default = first.data()                               # what a fresh note looks like
    first.click_x()
    workspace.wait_note_count(0)

    note = workspace.add_note(SPOT)
    note.type_text(TEXT, replace=True)
    note.resize_by(80, 60)
    note.click_x()
    workspace.wait_note_count(0)

    new = workspace.add_note(SPOT).data()
    assert TEXT not in new["text"], "The old note's text came back"
    assert new["text"] == default["text"]
    assert (new["width"], new["height"]) == (default["width"], default["height"]), (
        f"New note is {new['width']}x{new['height']}, default is {default['width']}x{default['height']}")


@pytest.mark.xfail(strict=True, reason="Known issue (raise with VEX): Add Note records 2 undo steps -- "
                   "the extra Undo jumps the note to the workspace's top-left corner instead of removing it")
def test_cm43a_undo_removes_text_then_note(workspace):
    """CM-43a: Add Note, type, then Undo twice -> the 1st Undo removes the
    typed text (note stays), the 2nd removes the note."""
    note = workspace.add_note(SPOT)
    default_text = note.data()["text"]
    note.type_text(TEXT)
    assert TEXT in note.data()["text"]
    workspace.use_menu("Undo")
    assert workspace.note_count() == 1, "The 1st Undo removed the whole note"
    assert note.data()["text"] == default_text, "The 1st Undo didn't remove the typed text"
    workspace.use_menu("Undo")
    workspace.wait_note_count(0)


def test_cm44_notes_change_independently(workspace):
    """CM-44: 3 notes; edit the 2nd, move the 3rd, delete the 1st -> each
    change only affects that note."""
    first = workspace.add_note((0.2, 0.25))
    second = workspace.add_note((0.55, 0.25))
    third = workspace.add_note((0.35, 0.7))

    snap = {n["id"]: n for n in workspace.notes()}
    second.type_text(" EDITED")
    now = {n["id"]: n for n in workspace.notes()}
    assert now[second.id]["text"].endswith("EDITED")
    assert now[first.id] == snap[first.id] and now[third.id] == snap[third.id], "Editing note 2 changed another note"

    snap = now
    third.drag_by(150, 0)
    now = {n["id"]: n for n in workspace.notes()}
    assert now[third.id]["x"] > snap[third.id]["x"] + 50, "Note 3 didn't move"
    assert now[first.id] == snap[first.id] and now[second.id] == snap[second.id], "Moving note 3 moved another note"

    snap = now
    first.click_x()
    workspace.wait_note_count(2)
    now = {n["id"]: n for n in workspace.notes()}
    assert first.id not in now
    assert now[second.id] == snap[second.id] and now[third.id] == snap[third.id], "Deleting note 1 changed another note"


def test_cm45_note_menu_has_remove_note(workspace):
    """CM-45: right-click a note's top bar -> only "Remove Note"."""
    note = workspace.add_note(SPOT)
    note.open_menu(workspace.menu)
    assert workspace.menu.labels() == ["Remove Note"]


def test_cm46_remove_note_then_undo(workspace):
    """CM-46."""
    note = workspace.add_note(SPOT)
    note.type_text(TEXT, replace=True)
    note.open_menu(workspace.menu)
    workspace.menu.choose("Remove Note")
    workspace.wait_note_count(0)
    workspace.use_menu("Undo")
    workspace.wait_note_count(1)
    assert workspace.notes()[0]["text"] == TEXT
