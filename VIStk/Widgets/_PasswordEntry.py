"""PasswordEntry widget (0.6.6).

A ``ttk.Entry`` for a password, with an eye at its right edge that shows
what has been typed: hovering the eye shows it while the pointer is there,
and clicking it keeps it shown until clicked again.

Usage::

    from VIStk.Widgets import PasswordEntry
    pw = PasswordEntry(parent, textvariable=password, width=24)
    pw.grid(row=0, column=1)

    pw.revealed            # -> True while the password is showing
    pw.set_revealed(False) # hide it again (e.g. after a failed sign-in)

It is an ordinary ``ttk.Entry`` otherwise -- ``textvariable``, ``font``,
``bind``, ``state`` and the rest all work -- so it drops in wherever an entry
for a password already is.  The eye hides while the entry is disabled.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


def _eye_icon(size: int = 16, crossed: bool = False) -> ImageTk.PhotoImage:
    """An eye: an almond outline round an iris and pupil -- crossed through
    with a slash for "hidden".

    Drawn rather than loaded, so the widget ships no image files, and drawn at
    four times the size and scaled down so its edges come out smooth.
    """
    u = 4 * size / 16                     # one pixel of the finished icon
    ink = (74, 79, 85, 255)
    img = Image.new("RGBA", (4 * size, 4 * size), (0, 0, 0, 0))
    pen = ImageDraw.Draw(img)
    width = round(1.4 * u)
    #The almond: the two arcs of an eye's outline.
    pen.arc((1 * u, 3 * u, 15 * u, 19 * u), 205, 335, fill=ink, width=width)
    pen.arc((1 * u, -3 * u, 15 * u, 13 * u), 25, 155, fill=ink, width=width)
    pen.ellipse((5 * u, 4.5 * u, 11 * u, 10.5 * u), outline=ink, width=width)
    pen.ellipse((6.9 * u, 6.4 * u, 9.1 * u, 8.6 * u), fill=ink)
    if crossed:
        clear = (0, 0, 0, 0)
        pen.line((2.2 * u, 13.4 * u, 13.8 * u, 1.8 * u), fill=clear, width=round(3.4 * u))
        pen.line((2.2 * u, 13.4 * u, 13.8 * u, 1.8 * u), fill=ink, width=width)
    return ImageTk.PhotoImage(img.resize((size, size), Image.LANCZOS))


class PasswordEntry(ttk.Entry):
    """``ttk.Entry`` for a password, with a show / hide eye at its right edge."""

    def __init__(self, master=None, *, mask: str = "•", eye_size: int = 16, **kwargs):
        """
        Args:
            mask:      The character shown for each typed one (default "•").
            eye_size:  The eye icon's size in pixels.
            **kwargs:  Forwarded to :class:`ttk.Entry` (``textvariable``,
                       ``width``, ``font`` ...); ``show`` is the widget's own.
        """
        kwargs.pop("show", None)
        super().__init__(master, show=mask, **kwargs)
        self._mask = mask
        self._latched = False     # clicked: stays shown
        self._hover = False       # pointer on the eye: shown while there
        #?Both images are kept on the widget: Tk drops a PhotoImage nothing
        # in Python holds.
        self._img_hidden = _eye_icon(eye_size, crossed=True)
        self._img_shown = _eye_icon(eye_size)
        style = ttk.Style(self)
        field = style.lookup("TEntry", "fieldbackground") or "white"
        self._eye = tk.Label(self, image=self._img_hidden, bg=field, bd=0, cursor="hand2")
        self._eye.place(relx=1.0, rely=0.5, anchor="e", x=-3)
        self._eye.bind("<Enter>", lambda _e: self._set_hover(True))
        self._eye.bind("<Leave>", lambda _e: self._set_hover(False))
        self._eye.bind("<Button-1>", lambda _e: self.set_revealed(not self._latched))

    @property
    def revealed(self) -> bool:
        """True while the password is showing (latched or hovered)."""
        return self._latched or self._hover

    def set_revealed(self, shown: bool) -> None:
        """Keep the password shown (True) or hidden (False), as a click does."""
        self._latched = bool(shown)
        self._refresh()

    def _set_hover(self, on: bool) -> None:
        self._hover = on
        self._refresh()

    def _refresh(self) -> None:
        shown = self.revealed
        self.configure(show="" if shown else self._mask)
        self._eye.configure(image=self._img_shown if shown else self._img_hidden)

    def state(self, statespec=None):
        """``ttk.Entry.state``, hiding the eye while the entry is disabled."""
        result = super().state(statespec) if statespec is not None else super().state()
        if statespec is not None:
            if self.instate(["disabled"]):
                self._latched = self._hover = False
                self._refresh()
                self._eye.place_forget()
            else:
                self._eye.place(relx=1.0, rely=0.5, anchor="e", x=-3)
        return result
