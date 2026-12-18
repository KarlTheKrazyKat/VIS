"""AutocompleteEntry widget (0.5.0).

A drop-in :class:`ttk.Entry` that filters a candidate list as the user
types and shows the matches in a popup ``Listbox``::

    cities = ["Boston", "Chicago", "Cleveland", "Columbus", "Dallas", ...]
    AutocompleteEntry(parent, values=cities).pack(fill="x")

The candidate list can be a static iterable or a callable returning an
iterable — use the callable form for dynamic lookups (e.g. database
prefix queries).

Keyboard:

- ``Down`` / ``Up`` move the highlight in the popup
- ``Return`` accepts the highlighted entry
- ``Escape`` closes the popup without changing the entry text
- ``Tab`` accepts the first match

With ``preselect=False`` the popup opens with nothing highlighted, so
``Return`` reaches the entry's own handlers (a search box's "run the
search") until the user arrows into the list; ``Tab`` still takes the first
match.  For an entry whose suggestions appear on almost every keystroke.

A field that holds several items -- a To line of email addresses -- passes
``separators=", ;"``: only the item after the last separator is completed,
and an accepted one replaces just that item and is followed by the first
separator and a space, ready for the next.  ``insert=`` turns the chosen
suggestion into the text put in the field (a suggestion can show more than
goes in), and ``match="source"`` keeps a callable's suggestions as it gives
them, for a lookup that matches on more than the suggestion's own words::

    AutocompleteEntry(parent, values=lookup, match="source", separators=",;",
                      insert=lambda label: addresses[label])
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable


class AutocompleteEntry(ttk.Entry):
    """``ttk.Entry`` with a filtered dropdown of suggestions."""

    def __init__(self, master, *,
                 values: Iterable[str] | Callable[[str], Iterable[str]] = (),
                 max_results: int = 8,
                 case_sensitive: bool = False,
                 match: str = "prefix",
                 preselect: bool = True,
                 separators: str = "",
                 insert: Callable[[str], str] | None = None,
                 **kwargs):
        """
        Args:
            master:         Parent widget.
            values:         Either an iterable of suggestion strings, or
                            a callable taking the current entry text and
                            returning an iterable.
            max_results:    Cap on the number of suggestions shown.
            case_sensitive: When ``False`` (default), matching ignores
                            case.
            match:          ``"prefix"`` (default), ``"contains"``, or
                            ``"source"`` (a callable's suggestions are
                            kept as given: it has done the matching).
            preselect:      ``True`` (default) highlights the first match
                            whenever the popup refreshes, so ``Return``
                            accepts it.  ``False`` highlights nothing until
                            ``Down`` / ``Up``; ``Return`` with nothing
                            highlighted closes the popup and passes through.
            separators:     ``""`` (default): the whole text is completed.
                            Otherwise the characters that split the text
                            into items; only the last item is completed.
            insert:         Optional callable turning the chosen suggestion
                            into the text that goes in the field.
            **kwargs:       Forwarded to :class:`ttk.Entry`.  If a
                            ``textvariable`` is not supplied one is
                            created and exposed as ``self.var``.
        """
        if "textvariable" not in kwargs:
            kwargs["textvariable"] = tk.StringVar()
        super().__init__(master, **kwargs)
        self.var: tk.StringVar = kwargs["textvariable"]
        self._values_src = values
        self._max_results = max_results
        self._case_sensitive = case_sensitive
        self._match_mode = match if match in ("prefix", "contains", "source") else "prefix"
        self._preselect = preselect
        self._separators = separators
        self._insert = insert

        self._popup: tk.Toplevel | None = None
        self._listbox: tk.Listbox | None = None
        self._suppress_next_show = False
        self._configure_tag: str | None = None
        self._configure_top: tk.Misc | None = None

        self.var.trace_add("write", lambda *_: self._on_text_change())
        self.bind("<Down>",   self._on_down,   add="+")
        self.bind("<Up>",     self._on_up,     add="+")
        self.bind("<Return>", self._on_return, add="+")
        self.bind("<Escape>", self._on_escape, add="+")
        self.bind("<Tab>",    self._on_tab,    add="+")
        self.bind("<FocusOut>", self._on_focus_out, add="+")
        self.bind("<Destroy>",  lambda e: self._hide_popup(), add="+")

    # ── Public API ─────────────────────────────────────────────────────────

    def set_values(self,
                   values: Iterable[str] | Callable[[str], Iterable[str]]
                   ) -> None:
        """Replace the suggestion source."""
        self._values_src = values

    # ── Filtering ──────────────────────────────────────────────────────────

    def _split(self, text: str) -> tuple[str, str]:
        """(the items before the one being typed, the one being typed)."""
        if not self._separators:
            return "", text
        cut = max(text.rfind(ch) for ch in self._separators) + 1
        return text[:cut], text[cut:].lstrip()

    def _candidates(self, text: str) -> list[str]:
        if callable(self._values_src):
            try:
                raw = list(self._values_src(text))
            except Exception:
                raw = []
        else:
            raw = list(self._values_src)

        if not text:
            return raw[:self._max_results]

        if self._match_mode == "source":
            return raw[:self._max_results]
        needle = text if self._case_sensitive else text.lower()
        out: list[str] = []
        for v in raw:
            haystack = v if self._case_sensitive else v.lower()
            if self._match_mode == "prefix":
                ok = haystack.startswith(needle)
            else:
                ok = needle in haystack
            if ok:
                out.append(v)
                if len(out) >= self._max_results:
                    break
        return out

    # ── Popup lifecycle ────────────────────────────────────────────────────

    def _on_text_change(self) -> None:
        if self._suppress_next_show:
            self._suppress_next_show = False
            return
        self._refresh_popup()

    def _refresh_popup(self) -> None:
        text = self._split(self.var.get())[1]
        if self._separators and not text.strip():
            self._hide_popup()
            return
        matches = self._candidates(text)
        if not matches:
            self._hide_popup()
            return
        self._show_popup(matches)

    def _show_popup(self, matches: list[str]) -> None:
        if self._popup is None:
            self._popup = tk.Toplevel(self)
            self._popup.overrideredirect(True)
            # Scope the popup to its own window rather than the whole desktop
            # (a global "-topmost" would float above other applications too).
            top = self.winfo_toplevel()
            self._popup.transient(top)
            self._popup.lift(top)
            # Keep the popup glued to the entry when its window moves/resizes.
            # Route the <Configure> handler through a private bindtag so our
            # cleanup only ever removes our own binding — it can never clobber
            # another <Configure> handler on the window (and sidesteps the
            # unbind-by-funcid behaviour that differs across Tk versions).
            self._configure_top = top
            self._configure_tag = f"_AutocompletePopup{id(self)}"
            # Defer to after_idle: a <Configure> on the toplevel fires before
            # the geometry manager has re-laid-out the entry, so reading the
            # entry's width synchronously here yields the stale (pre-resize)
            # value.  Positioning once Tk is idle sees the settled geometry.
            top.bind_class(self._configure_tag, "<Configure>",
                           lambda _e: self.after_idle(self._position_popup))
            if self._configure_tag not in top.bindtags():
                top.bindtags(top.bindtags() + (self._configure_tag,))
            self._listbox = tk.Listbox(
                self._popup,
                height=min(len(matches), self._max_results),
                activestyle="dotbox",
                exportselection=False,
            )
            self._listbox.pack(fill="both", expand=True)
            self._listbox.bind("<ButtonRelease-1>", self._on_click)
        else:
            self._listbox.configure(height=min(len(matches), self._max_results))

        self._listbox.delete(0, "end")
        for m in matches:
            self._listbox.insert("end", m)
        self._listbox.selection_clear(0, "end")
        if matches and self._preselect:
            self._listbox.selection_set(0)
            self._listbox.activate(0)

        self._position_popup()

    def _position_popup(self) -> None:
        """Place the popup just below the entry, tracking the entry's window."""
        if self._popup is None or self._listbox is None:
            return
        try:
            x = self.winfo_rootx()
            y = self.winfo_rooty() + self.winfo_height()
            w = self.winfo_width()
        except tk.TclError:
            return
        self._popup.geometry(
            f"{max(w, 120)}x{self._listbox.winfo_reqheight()}+{x}+{y}")

    def _hide_popup(self) -> None:
        if self._configure_tag is not None and self._configure_top is not None:
            try:
                top = self._configure_top
                top.bindtags(tuple(t for t in top.bindtags()
                                   if t != self._configure_tag))
                top.unbind_class(self._configure_tag, "<Configure>")
            except tk.TclError:
                pass
            self._configure_tag = None
            self._configure_top = None
        if self._popup is not None:
            try:
                self._popup.destroy()
            except tk.TclError:
                pass
        self._popup = None
        self._listbox = None

    # ── Key handlers ───────────────────────────────────────────────────────

    def _selected_index(self) -> int | None:
        if self._listbox is None:
            return None
        sel = self._listbox.curselection()
        return sel[0] if sel else None

    def _move_selection(self, delta: int) -> None:
        if self._listbox is None:
            return
        n = self._listbox.size()
        if n == 0:
            return
        cur = self._selected_index()
        new = 0 if cur is None else (cur + delta) % n
        self._listbox.selection_clear(0, "end")
        self._listbox.selection_set(new)
        self._listbox.activate(new)
        self._listbox.see(new)

    def _accept(self, idx: int | None = None) -> None:
        if self._listbox is None:
            return
        if idx is None:
            idx = self._selected_index()
        if idx is None:
            return
        value = self._listbox.get(idx)
        if self._insert is not None:
            value = self._insert(value)
        if self._separators:
            before = self._split(self.var.get())[0]
            if before and not before.endswith(" "):
                before += " "
            value = f"{before}{value}{self._separators[0]} "
        self._suppress_next_show = True
        self.var.set(value)
        self.icursor("end")
        self._hide_popup()

    def _on_down(self, _event):
        if self._listbox is None:
            self._refresh_popup()
            return "break"
        self._move_selection(+1)
        return "break"

    def _on_up(self, _event):
        if self._listbox is None:
            return
        self._move_selection(-1)
        return "break"

    def _on_return(self, _event):
        if self._listbox is None:
            return
        if self._selected_index() is None:
            # Nothing highlighted (preselect=False and no arrowing yet): this
            # Return is the entry's, not the popup's.
            self._hide_popup()
            return
        self._accept()
        return "break"

    def _on_tab(self, _event):
        if self._listbox is None:
            return
        self._accept(0)
        # Allow normal tab traversal afterwards.
        return None

    def _on_escape(self, _event):
        if self._listbox is None:
            return
        self._hide_popup()
        return "break"

    def _on_click(self, _event):
        self._accept()

    def _on_focus_out(self, _event):
        # Close on focus-out unless focus moved into the popup itself.
        try:
            new_focus = self.focus_get()
        except tk.TclError:
            new_focus = None
        if new_focus is not None and self._listbox is not None and (
                str(new_focus).startswith(str(self._listbox))):
            return
        self._hide_popup()
