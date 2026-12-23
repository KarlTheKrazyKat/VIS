"""Right-click Cut / Copy / Paste / Select All on every text box (0.6.7).

:func:`install_edit_menu` is called once per application, by :class:`Root` and by the
Host for its hidden root, and covers every entry, combobox, spinbox and text box in
every window from then on.  Screens do nothing.

A widget that binds ``<Button-3>`` itself keeps its own menu and doesn't get this one.
"""

import tkinter as tk

from VIStk.Widgets._ContextMenu import ContextMenu


def _items(event) -> list:
    """The four items, greyed where they would do nothing."""
    widget = event.widget
    text = isinstance(widget, tk.Text)
    if hasattr(widget, "instate"):              # ttk: widget.state([...]) doesn't show in cget("state")
        editable = not (widget.instate(["disabled"]) or widget.instate(["readonly"]))
    else:
        editable = str(widget.cget("state")) not in ("disabled", "readonly")
    selected = bool(widget.tag_ranges("sel") if text else widget.selection_present())
    try:
        if not text and str(widget.cget("show")):
            selected = False                    # a masked password: Tk would only copy its dots
    except tk.TclError:
        pass                                    # a spinbox has no -show
    try:
        clipboard = bool(widget.clipboard_get())
    except tk.TclError:
        clipboard = False                       # empty, or not text

    def edit(action):
        widget.event_generate(action)
        widget.event_generate("<KeyRelease>")   # for a screen that looks at the box after each key

    def select_all():
        if text:
            widget.tag_add("sel", "1.0", "end-1c")
        else:
            widget.selection_range(0, "end")
            widget.icursor("end")

    return [
        {"label": "Cut", "command": lambda: edit("<<Cut>>"),
         "state": "normal" if selected and editable else "disabled"},
        {"label": "Copy", "command": lambda: widget.event_generate("<<Copy>>"),
         "state": "normal" if selected else "disabled"},
        {"label": "Paste", "command": lambda: edit("<<Paste>>"),
         "state": "normal" if clipboard and editable else "disabled"},
        {"separator": True},
        {"label": "Select All", "command": select_all},
    ]


def install_edit_menu(root: tk.Misc) -> None:
    """Give every text box of *root*'s application the menu, now and later ones."""
    menu = ContextMenu(items=_items)

    def show(event):
        widget = event.widget
        if isinstance(widget, str) or widget.bind("<Button-3>"):
            return
        widget.focus_set()
        menu.popup(event.x_root, event.y_root, event)

    for name in ("Entry", "Spinbox", "Text", "TEntry", "TCombobox", "TSpinbox"):
        root.bind_class(name, "<Button-3>", show)
