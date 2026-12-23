"""Tests for the right-click Cut / Copy / Paste / Select All menu (0.6.7).

The menu itself is never opened (tk_popup waits for a click): it is recorded and
its items are invoked.

Run: python tests/test_edit_menu.py
"""
import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from VIStk.Objects import Root, SubRoot  # noqa: E402
from VIStk.Widgets import AutocompleteEntry, PasswordEntry  # noqa: E402

_failures = []
opened = []
tk.Menu.tk_popup = lambda self, x, y, entry="": opened.append(self)


def check(name, good):
    print(("ok   " if good else "FAIL ") + name)
    if not good:
        _failures.append(name)


def right_click(widget):
    """{label: (state, invoke)} of the menu a right click opens, or None."""
    opened.clear()
    widget.update()
    widget.event_generate("<Button-3>", x=5, y=5)
    widget.update()
    if not opened:
        return None
    menu = opened[-1]
    return {menu.entrycget(i, "label"): (menu.entrycget(i, "state"), lambda i=i: (menu.invoke(i), widget.update()))
            for i in range(menu.index("end") + 1) if menu.type(i) == "command"}


def states(menu):
    return "".join("X" if menu[label][0] == "normal" else "-" for label in ("Cut", "Copy", "Paste", "Select All"))


root = Root(project=False)
root.geometry("500x500+60+60")
# This window's own clipboard, so the real one is never touched.
root.tk.eval("""
    set ::board ""
    proc clipboard {op args} {
        switch $op {
            clear {set ::board ""}
            append {append ::board [lindex $args end]}
            get {if {$::board eq ""} {error "nothing copied"}; return $::board}
        }
    }
    catch {tk::GetSelection . CLIPBOARD}
    proc ::tk::GetSelection {w {sel PRIMARY}} {clipboard get}
""")
try:
    top = SubRoot(root)
    top.geometry("400x300+80+80")
    boxes = {"Entry": tk.Entry(root), "Spinbox": tk.Spinbox(root), "ttk.Entry": ttk.Entry(root),
             "ttk.Combobox": ttk.Combobox(root), "ttk.Spinbox": ttk.Spinbox(root), "Text": tk.Text(root, height=2),
             "an entry in a popup": ttk.Entry(top), "AutocompleteEntry": AutocompleteEntry(root, values=["204SY1"])}
    for name, box in boxes.items():
        box.pack()
        text = isinstance(box, tk.Text)
        value = (lambda box=box: box.get("1.0", "end-1c")) if text else box.get
        box.insert("1.0" if text else 0, "204SY1")
        root.clipboard_clear()
        check(f"{name}: nothing to paste", states(right_click(box)) == "---X")
        root.clipboard_append("-YT0")
        menu = right_click(box)
        check(f"{name}: nothing selected, only Paste and Select All", menu and states(menu) == "--XX")
        menu["Select All"][1]()
        keys = []
        box.bind("<KeyRelease>", lambda e: keys.append(1), add="+")
        menu = right_click(box)
        check(f"{name}: all four once selected", states(menu) == "XXXX")
        menu["Copy"][1]()
        check(f"{name}: copies", root.clipboard_get() == "204SY1" and value() == "204SY1" and not keys)
        right_click(box)["Cut"][1]()
        check(f"{name}: cuts", root.clipboard_get() == "204SY1" and value() == "")
        right_click(box)["Paste"][1]()
        check(f"{name}: pastes", value() == "204SY1")
        check(f"{name}: cut and paste count as typing", len(keys) == 2)

    box = boxes["ttk.Entry"]
    box.selection_range(0, "end")
    for how in (lambda: box.configure(state="readonly"), lambda: box.state(["!disabled", "readonly"])):
        how()
        check("read only: Copy and Select All", states(right_click(box)) == "-X-X")
    box = boxes["Text"]
    box.tag_add("sel", "1.0", "end")
    box.configure(state="disabled")
    check("disabled text: Copy and Select All", states(right_click(box)) == "-X-X")

    secret = PasswordEntry(root)
    secret.pack()
    secret.insert(0, "hunter2")
    secret.selection_range(0, "end")
    check("a masked password can't be cut or copied", states(right_click(secret)) == "--XX")

    box, mine = boxes["Entry"], []
    box.bind("<Button-3>", lambda e: mine.append(1))
    check("a box with its own right-click menu keeps it", right_click(box) is None and mine == [1])

    everywhere = []
    root.bind_all("<ButtonPress>", lambda e: everywhere.append(1))
    right_click(boxes["ttk.Combobox"])
    check("the click still reaches the application's own bindings", everywhere == [1])
    boxes["ttk.Combobox"].destroy()
    check("and the menu survives the box it was last opened on", right_click(boxes["Spinbox"]) is not None)
finally:
    root.destroy()

print(f"\n{len(_failures)} failure(s)")
sys.exit(1 if _failures else 0)
