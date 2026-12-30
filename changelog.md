# Changelog and Roadmap

## Released

### 0.3 Release

#### Changes

Releasing

- Added release command to release version of project
- Using internal project.json to build spec file to create release
- Can switch from Screen to Screen using internal methods (os)
- Can release single Screen
- Releasing creates Installers for the project

Screen Functionality

- Default Form Changed
- Currently active Screen is tracked
- Can load with args

#### Objects

New

- VIMG can bind image path resizing to widget

#### Widgets

New

- Window
- Root Widget (Tk, Window)
- SubRoot Widget (TopLevel, Window)
- WindowGeometry
- LayoutFrame (ttk.Frame)
- QuestionWindow (SubRoot)
- ScrollableFrame (ttk.Frame)
- ScrollMenu (ScrollableFrame)

Updated

- Menu: buttons highlight on hover
- 

```
: can provide screennames instead of paths
```

- MenuItem(Button): now menuitem is the button and text autosizes
- 

```
            : will use screen.load() if provided with screenname
```

---

### 0.4.1 Screen Management

**Single-instance screens**

- New `single_instance` boolean field in each screen's `project.json` entry (default `false`)
- `Screen.__init__` reads and exposes `screen.single_instance`
- When `Host.open()` is called for a screen with `single_instance: true` that is already open anywhere (main window or any `DetachedWindow`), the existing tab is focused rather than creating a new instance; the `(2)` / `(3)` suffix logic is skipped entirely
- Set via `VIS edit <screenname> single_instance true`

`VIS rename <screenname> <newname>`

- Validates `newname` against the same rules as `VIS add screen` (no reserved words, valid identifier, no conflicts)
- Renames the screen's key in `project.json → Screens`
- Renames the script file on disk if the filename matches the old screen name pattern (`oldname.py` → `newname.py`); updates the `script` field accordingly
- Renames `Screens/<oldname>/` → `Screens/<newname>/`
- Renames `modules/<oldname>/` → `modules/<newname>/` and renames `m_<oldname>.py` → `m_<newname>.py` inside it
- Rewrites all `Screens.<oldname>.` and `modules.<oldname>.` import references inside the screen script
- Updates `default_screen` in `project.json` if it matches the old name
- Runs `stitch` automatically after rename so import blocks are regenerated clean
- `rename` and `Rename` added to `_RESERVED_VIS_COMMANDS`

`VIS edit <screenname> <attribute> <value>`

- Directly sets any attribute in the screen's `project.json` subdictionary
- Editable attributes: `script`, `release`, `icon`, `desc`, `tabbed`, `single_instance`, `version`, `current`
- Type coercion applied automatically by attribute:
  - `release`, `tabbed`, `single_instance` — `true`/`yes`/`1` → `True`; `false`/`no`/`0` → `False`
  - `icon`, `current` — `none`/`null` → `None`; any other string stored as-is
  - `version` — stored as string; must be valid `major.minor.patch` format
  - `script` — stored as plain string; rejects the value if the file does not exist in the project root
  - `desc` — stored as plain string
- Prints confirmation of old and new value
- Rejects unknown attribute names with a clear error rather than silently writing garbage keys
- Keeps the in-memory `Screen` object in sync immediately after writing
- `edit` and `Edit` added to `_RESERVED_VIS_COMMANDS`

---

### 0.4.2 Menus

**Three-layer menubar model**

The `HostMenu` menubar is now structured as three permanent layers in order:

1. **Built-in layer** — the "App" cascade (Close Window / Quit), always first, built automatically by `attach()`
2. **Project layer** — app-wide cascades defined once in `Host.py` at startup; never cleared during normal use
3. **Screen layer** — cascades contributed by the active tab via `configure_menu(menubar)`; all cleared automatically on tab deactivation

`HostMenu` **changes**

- `set_project_items(items, label)` — new method; appends one cascade to the project layer; calling it multiple times adds multiple project-layer cascades in order; these persist across all tab changes
- `clear_project_items()` — removes all project-layer cascades; intended for teardown, not normal use
- `set_screen_items(items, label)` — behaviour change: **accumulates** rather than replaces; calling it multiple times within a single `configure_menu` hook adds multiple screen-layer cascades side by side; still the right method for screen contributions
- `clear_screen_items()` — unchanged signature; now removes **all** accumulated screen cascades (tracked internally as a list of labels rather than a single slot)
- `_project_labels: list[str]` replaces nothing (new); `_screen_labels: list[str]` replaces the single `_screen_cascade` / `_screen_label` pair

**Usage pattern**

Project-wide items are set once in `Host.py` after `Host()` is created:

```
host = Host()
host.HostMenu.set_project_items([
    {"label": "File", "items": [
        {"label": "New",  "command": new_fn},
        {"separator": True},
        {"label": "Exit", "command": host.quit_host},
    ]},
    {"label": "Help", "items": [
        {"label": "About", "command": about_fn},
    ]},
], label="File")
```

Screen-specific items are contributed as before via `configure_menu`:

```
def configure_menu(menubar):
    menubar.set_screen_items([
        {"label": "Export PDF", "command": export_pdf},
        {"label": "Print",      "command": print_fn},
    ], label="Work Orders")
```

A screen that needs more than one cascade on the menu bar calls `set_screen_items` multiple times in one `configure_menu` call — all are cleared together on deactivation.

`VIS add screen <name> menu <menuname>`

- `Screen.addMenu(menu)` implemented (was a stub)
- Creates `modules/<screen>/m_<menuname>.py` containing a `configure_menu(menubar)` function pre-filled with a commented cascade template
- If `modules/<screen>/m_<screenname>.py` (the hooks module) already exists and does not define `configure_menu`, a delegation function is appended so the new menu module is wired in automatically
- If `configure_menu` already exists in the hooks module, import instructions are added as comments for manual wiring
- The generated file is a standard module file — developer fills in the item specs and it is picked up on next Host launch

**Installer & Release fixes**

- Replaced `from tkinter import *` with `import tkinter as tk` in `Installer.py` — the wildcard import shadowed the builtin `all()`, breaking the "Select All" checkbox logic
- Fixed `shortcut()`: used stale loop variable `i` instead of `name`, and called nonexistent `user_desktop_dir()` instead of `platformdirs.user_desktop_path()`
- Removed stale `i_file.close()` in `makechecks` that closed the root icon handle instead of per-screen handles
- Fixed `extal()`: only `chmod +x` actual binaries on Linux (no extension or `.sh`), not every extracted file
- Replaced `os.mkdir` with `os.makedirs(exist_ok=True)` in `adjacents()` so nested directories don't fail
- Deduplicated `installables` list to prevent duplicate checkboxes
- Replaced `source.index(i)` with `enumerate` in `makechecks` to avoid wrong indices with duplicate names
- Added `archive.close()` calls in quiet mode exit and GUI close button to release the zip handle
- Fixed prefix matching in extraction: `file.startswith(i)` → `file == i or file.startswith(i + ".") or file.startswith(i + "/")` to prevent false matches
- Fixed `_internal` filter: added trailing slash (`_internal/`) so files with `_internal` in their name are not incorrectly excluded from installables
- Fixed `previous()`: module-level `next_btn` reference is now updated via `global next_btn` so Back→Next round-trips don't crash
- Replaced four redundant extraction loops with a single-pass install + progress bar UI (filename above bar, installed/total size below-left, percentage below-right)
- Added version display: app version in installer header, per-screen versions next to checkboxes
- Fixed `binstall()`: takes a separate `selected_screens` parameter so installation proceeds regardless of shortcut checkbox state
- Replaced manual argument parsing with `ArgHandler`; added `--Help`, `--Path`, and `--Desktop` flags with enforcement that `--Desktop` and `--Path` require `--Quiet`
- `--Quiet` with no screen names now defaults to installing all screens
- Added `binaries.zip` existence check with user-friendly error message on missing archive
- Removed unused `shutil` import
- Fixed `newVersion()` in `_Release.py`: compared `self.Version == "Major"` (Version object vs string) → `self.type == "Major"`
- Added user confirmation prompt in `newVersion()` before applying a version change, with revert on cancel
- Re-enabled `newVersion()` call in `release()` (was commented out)
- Collapsed duplicated path logic in `clean()` into a single `pendix`/`out_dir` variable + loop
- Removed `os.chdir()` from `release()`; all paths are now explicit with `cwd=` parameter for subprocess calls

**Cached installer builds**

- `_Release.py` no longer runs PyInstaller for the installer on every release; the base installer exe is compiled once and cached in `.VIS/cache/`
- On subsequent releases, `binaries.zip` is appended directly to the cached base exe — `ZipFile(sys.executable)` reads the appended zip from the end of the file
- A SHA-256 hash of `Installer.py` + the icon file is stored alongside the cache; the base is only recompiled when the installer source or icon changes
- `Installer.py` tries self-contained mode first (`sys.frozen` + `ZipFile(sys.executable)`), falls back to external `binaries.zip` for development/testing

**Auto-launch after install**

- Optional "Launch \[AppName\]" checkbox on the completion page, checked by default
- On Close, launches the default screen binary (which starts the Host if not running); falls back to the first installed screen if the default was not selected
- Checkbox only appears when at least one screen was installed

**Documentation updates**

- `HostMenu` section updated to describe all three layers and the accumulate behaviour of `set_screen_items`
- `configure_menu` hook documentation updated with a multi-cascade example
- `VIS add screen <name> menu <menuname>` added to the CLI reference

---

### 0.4.0 Host and Tabbed Screens

**Host object**

- `Host` — persistent `Root` subclass; hides to system tray on window close; never destroys
- Host registers itself in the Windows startup registry on first run (`_register_startup`)
- Host is always the parent process and sole owner of the Tk root window
- Closing the Host window hides it to tray; `VIS stop` or tray Quit fully shuts it down
- Thread-safe cross-thread call queue (`queue.SimpleQueue`) polled by `_poll_main_queue`; pystray and IPC threads never call Tkinter directly
- `_HOST_INSTANCE` module-level singleton; `Project.open()` checks it to route navigation

**TabManager and TabBar**

- `TabManager` object — `Frame` subclass that owns the tab strip and content area; sits at the top level of the Host window
- `TabBar` widget — row of clickable tabs; flat buttons with configurable background colours; active/inactive/hover states; close button per tab; vertical separator between tabs
- Tab buttons show the screen icon (16×16 PIL image) to the left of the screen name when an icon is configured
- Full hover behaviour: hovering the tab name button changes both the name and close button together; hovering the close button alone changes only the close button to IndianRed

**Screen navigation**

- `host.open(screen)` — unified navigation; tabbed screens open as Frame tabs inside Host window; standalone screens open as `Toplevel` windows within the Host process
- `TabManager.open_tab` / `TabManager.close_tab` — full tab lifecycle including `setup()`, `on_activate()`, `on_deactivate()` hooks
- `__VIS_CLOSE__:<name>` IPC message — a screen can ask the Host to close itself

**IPC**

- `send_to_host(project_title, message)` — sends any message to a running Host via localhost TCP
- Host writes its port to `%TEMP%/<ProjectTitle>_vis_host.port` on startup; removed on quit
- IPC messages: screen name (open), `__VIS_QUIT__` (shut down), `__VIS_CLOSE__:<name>` (close one screen)

**Screen hooks**

- `setup(parent)` — called with the tab Frame when the Host opens a screen as a tab; all widget creation must be inside this function so the module can be imported without side-effects
- `configure_menu(menubar)` — called when a tab activates; screen contributes items to `HostMenu`; items cleared on deactivation
- `on_activate()` / `on_deactivate()` — lifecycle hooks called on tab focus change

**Screen template**

- Hook stubs (`configure_menu`, `on_activate`, `on_deactivate`) placed before `setup()` so `stitch()` cannot overwrite them
- All widget creation sections (`#%Screen Grid`, `#%Screen Elements`) placed inside `setup(parent)` to avoid import side-effects
- Standalone entry point uses `if __name__ == "__main__":` guard; imports `root, frame` from `Screens/root.py` only in that block
- `_replace_section` regex fixed: `(?=\n?[ \t]*#%)` — the `\n` is now optional so adjacent `#%` markers (no blank line between) are handled correctly

**VIS commands**

- `VIS stop` — sends `__VIS_QUIT__` to a running Host via IPC
- `VIS <ProjectName>` — starts the Host if not running (via `subprocess.Popen`), then sends the default screen name via IPC so the window surfaces automatically
- `VIS <ProjectName> <ScreenName>` — starts the Host if not running, then sends the screen name via IPC; no longer falls back to `os.execl`
- `VIS new` — prompts for default screen name after project creation

**Project creation**

- Project name defaults to the current folder name (press Enter to accept)
- Project name is validated against reserved VIS commands (`new`, `add`, `stop`, `stitch`, `release`, `-v`, etc.)
- `VIS new` prompts for a default screen immediately after project creation
- `Host.py` generated into `.VIS/Host.py` instead of the project root (not intended for user editing)
- `default_screen` stored under `defaults.default_screen` in `project.json` (previously top-level); backwards-compatible read path retained

**Dependencies added**

- `pystray` — cross-platform system tray support

**Tab drag-to-reorder**

- Tabs in the TabBar can be dragged left or right to change their display order
- An 8-pixel motion threshold distinguishes a drag from a click
- The tab click action is suppressed when a drag occurred in the same press

**InfoRow widget**

- `InfoRow` widget — `Frame` packed at the bottom of the Host window
- Left: active screen name and version (updated on tab focus change)
- Centre: project copyright string (static, set at Host startup)
- Right: live frames-per-second counter (updated once per second by `tick_fps`)

**Host quit closes managed screens**

- `_do_quit()` now calls `on_deactivate` hooks and destroys all managed Toplevels and tabs before tearing down the Tk root

**Layout constraint enforcement**

- `Layout` now stores its parent frame reference in `__init__`
- New `Layout.apply(widget, row, col, ...)` method places a widget with absolute pixel coordinates and re-places it automatically on every parent `<Configure>` event, enforcing the `minsize` and `maxsize` constraints set via `rowSize()` / `colSize()`
- Existing `cell()` method is unchanged — relative-placement workflows are unaffected

**Screen lifecycle additions**

- `Screen.close()` — sends `__VIS_CLOSE__:<name>` to the Host via IPC; asks the Host to close a specific tab or Toplevel from within the screen itself
- `Project.set_default_screen(name)` — persists the default screen name to `project.json`; called automatically when the first screen is created via `newScreen`
- `newScreen` now prompts whether the new screen should open as a tab inside the Host (`tabbed` field stored in `project.json`)

**VINFO / project metadata**

- `VINFO.copyright` field — separate copyright string stored under `metadata.copyright` in `project.json`; falls back to the company name if not set; used by `InfoRow`

**Bug fixes**

- `TabBar._btn_click` drag suppression: `_drag_active` is now cleared inside `_btn_click` rather than `_on_drag_release`; previously the flag was always `False` by the time `_btn_click` ran (Tk fires `command=` after `<ButtonRelease-1>` bindings), so clicking after a drag would incorrectly focus the tab
- `Layout.rowSize` / `colSize` list mutation: both methods now copy the caller's list before inserting the leading `0` sentinel; previously they mutated the original list in place, which could corrupt reused list variables

**Hook rename**

- `on_activate()` / `on_deactivate()` renamed to `on_focused()` / `on_unfocused()` across all framework code and the screen template
- `Host` and `TabManager` look for the new names; the screen template stubs are updated accordingly

**Lifecycle hooks in module file**

- `on_focused`, `on_unfocused`, and `configure_menu` are now looked up in `modules/<screen>/m_<screen>.py` first; the screen script is used as a fallback so that existing screens without a separate hooks file continue to work
- `Host._import_hooks(scr)` — imports the hooks module for a screen; returns `None` if the file does not exist
- `TabManager._get_hook(name, hook_name)` — priority lookup across hooks module and screen module
- `TabManager.open_tab` now accepts a `hooks` keyword argument; the hooks module is stored in the tab dict and passed through all lifecycle calls

**Tab right-click context menu**

- Right-clicking any tab button shows a context menu with three options: **Open in new window**, **Force refresh**, and **Close**
- **Open in new window** closes the tab in the current `TabManager` and opens it in a new `DetachedWindow`; `TabBar.on_tab_popout` → `TabManager._on_popout_request` → `TabManager.on_tab_popout` → `Host._on_tab_popout`
- **Force refresh** re-imports and re-runs `setup(parent)` for the tab; hooks module is also re-imported; tab is reopened at its original position
- **Close** closes the tab as if its close button were clicked

**Tab drag-to-detach**

- Releasing a dragged tab outside all registered `TabBar` instances fires `TabBar.on_drag_detach`
- `Host._on_tab_detach` closes the tab from the main `TabManager` and opens it in a new `DetachedWindow`

**Tab drag-to-merge**

- All live `TabBar` instances register in the module-level `_TABBAR_REGISTRY` list; they deregister in `TabBar.destroy()`
- `TabBar.owner` attribute (set by `TabManager.__init__`) links each bar to its owning manager
- During drag motion the cursor is checked against all registered bars; the hovered bar shows its insertion indicator at the would-be drop position
- On release over a different `TabBar`, that bar's `on_drag_merge(name, source_bar, insert_idx)` is fired once
- `TabManager._on_merge_request` closes the tab in the source manager and re-opens it in the receiving manager via `open_tab` (which re-calls `setup(parent)`)

**DetachedWindow**

- New `VIStk.Objects._DetachedWindow.DetachedWindow` class — wraps a `Toplevel` + `TabManager` for popped-out or drag-detached tabs
- Pop out from a `DetachedWindow` (right-click or drag-out) sends the tab back to the main Host `TabManager`
- Closing a `DetachedWindow` runs `on_unfocused` on all its tabs before destroying them
- `Host._do_quit()` closes all `DetachedWindow` instances before tearing down the main window

**Drag ghost window and insertion indicator**

- Dragging a tab shows a semi-transparent `overrideredirect(True)` ghost `Toplevel` that follows the cursor; the ghost replicates the tab label (and icon if present) at 75 % opacity
- Tabs do not slide during a drag; position is committed only on release
- A thin coloured vertical bar (insertion indicator) appears inside whichever `TabBar` the cursor is over, showing exactly where the tab will land
- On release: reorder in the same bar at the indicated position / merge into another bar at the indicated position / detach into a new `DetachedWindow` if the cursor is not over any bar
- Dragged tab is dimmed while the ghost is live; normal colour is restored on release
- `TabBar.get_tab_idx(name)` — returns the 0-based position of a tab
- `TabBar.set_insert_indicator(idx)` / `TabBar.clear_insert_indicator()` — placed via `place()` over the packed tab strip using `_INDICATOR_COLOR` (dodger blue)
- `TabBar.open_tab` and `TabManager.open_tab` now accept `insert_idx` to insert at a specific position
- `TabManager.force_refresh_tab(name)` — close and reopen at same position

**InfoRow copyright formatting**

- `©` and the current year are automatically prepended to the copyright string if they are not already present

**InfoRow app version display**

- The project version (from `project.json` `metadata.version`) is shown on the right of the InfoRow alongside the FPS counter in the form `v1.0.0 | 30.0 fps`

**Bug fix: tab insertion positions**

- `TabBar._reorder_to_idx` no longer applies the erroneous `old_idx < idx` index compensation; the index from `_get_insert_idx_at` is already in "without-dragged-tab" space so no adjustment is needed — with two tabs open all three positions (before first, between, after last) now work correctly

**Drag ghost cursor alignment**

- Ghost window positions with the cursor at the exact pixel offset it had within the original tab button (`_drag_btn_offset_x/y` stored on drag start); same alignment is used to position the new `DetachedWindow` when a tab is released outside all bars
- `TabBar._last_drag_btn_offset_x/y` persists the offset after the drag ends so Host can read it in `_on_tab_detach`

**Empty TabBar drop zone**

- When a `TabBar` has no open tabs it shrinks to a 28 px visible drop-zone strip styled with `_BG_EMPTY`
- During a drag hover the strip highlights (`_BG_HOVER_EMPTY`) and shows a full-width horizontal insertion indicator at the bottom edge
- `_update_empty_state()` is called after every `open_tab` / `close_tab`

**DetachedWindow gets menu, info bar, icon, and geometry**

- `DetachedWindow` now contains a `HostMenu` (App → "Close Window"), a `TabManager`, and an `InfoRow` matching the main Host layout
- `InfoRow` FPS is broadcast from `Host.tick_fps()` via `_fps_listeners`; `DetachedWindow` registers and deregisters automatically
- Window icon is loaded from the project's default icon
- Window is sized to match the Host window and positioned so the cursor lands on the tab button at the same offset as during the drag; the window is withdrawn before placement and shown only after the exact position is calculated from measured widget layout offsets
- `DetachedWindow` is created as a peer `Toplevel()` (no explicit parent) so all application windows are at the same level

**Empty DetachedWindow does not close**

- When all tabs are removed from a `DetachedWindow` (e.g. dragged elsewhere), the window remains open showing the empty drop-zone strip; only the user's X button or `quit_host()` closes it

**Window title management**

- Host window title defaults to `project.title`
- Title updates to `"project: screen"` when a tab activates and resets to `project.title` when all tabs close
- Per-screen characteristic info string: `"project: screen — info"` format; also shown in the tab button label as `"screen — info"`
- Same title pattern applied to `DetachedWindow`

**Per-screen characteristic info (**`set_tab_info`**)**

- `TabManager.set_tab_info(name, text_or_var)` — set a characteristic string for a tab; accepts a plain `str` or a `tkinter.StringVar` (traced automatically; tab label and window title update live)
- Module-level `set_tab_info(frame, text_or_var)` helper exported from `VIStk.Objects` — call from inside `setup(parent)` using the received `parent` frame
- StringVar traces are removed automatically when the tab closes (no leaked callbacks)
- `TabManager.on_tab_info_change` callback: `(name, info)` — wired to Host and DetachedWindow

**Multiple instances of the same screen**

- Opening a screen that is already open anywhere creates a new tab with a `(2)`, `(3)` suffix on the display name
- `base_name` stored in each tab entry maps the display name back to the screen registry entry for re-import, refresh, and popout operations

---

### 0.4.3 Split Layouts, Installer Uninstaller & Install Log

Allow the Host window's content area to be divided into multiple panes, each with its own `TabBar` and `TabManager`, with a draggable sash between panes. Two screens can then run side by side (or stacked) in a single window without spawning a `DetachedWindow`.

**Uninstaller**

- `Release.release()` generates an uninstaller executable alongside the installer
- Uninstaller reads `.VIS/install_log.json` to know exactly which files and shortcuts were created
- Removes all installed binaries, adjacent files, and desktop shortcuts
- Optionally deregisters from Windows Add/Remove Programs if the installer registered there

**Install log**

- Installer writes `.VIS/install_log.json` after a successful install — records every extracted file path, every shortcut created, the install location, and a timestamp
- The log is used by the uninstaller and by the update-in-place installer (0.4.4) to determine what is currently installed
- Quiet mode (`--Quiet`) also writes the install log

`SplitView` **widget**

- New widget (`VIStk/Widgets/_SplitView.py`) that replaces the single `TabManager` in `Host`
- Each instance wraps a `ttk.PanedWindow` (orient = `"horizontal"` or `"vertical"`) and holds two child slots; each slot is either a `TabManager` (leaf) or a nested `SplitView` (branch)
- This tree-of-panes model supports arbitrary split arrangements — splitting right and then down produces a `horizontal SplitView → [TabManager, vertical SplitView → [TabManager, TabManager]]`
- `SplitView.split(pane, direction)` — replaces the `TabManager` leaf at *pane* with a new `SplitView` containing the original pane and a fresh empty `TabManager`; `direction` is `"right"` or `"down"`
- `SplitView.remove_pane(pane)` — collapses the parent `SplitView` that contains *pane*, promoting the surviving sibling back to the parent's slot; if the root becomes a single `TabManager`, the `SplitView` wrapper is dissolved
- Sash positions are set to 50/50 by default; the user can drag them freely

**Focused pane**

- `SplitView.focused_pane: TabManager | None` tracks which pane the user last interacted with
- Clicking a tab in any pane sets that pane as focused; clicking anywhere in a pane's content frame also sets it focused
- The `HostMenu` and window title always reflect the focused pane's active tab — only one tab drives these at a time
- When the focused pane is removed (its last tab closed), focus transfers to the nearest remaining pane

**Right-click split actions**

Two new entries added to the `TabBar` right-click context menu:

- **Split right** — calls `on_tab_split(name, "right")` on the owning `TabManager`; `SplitView` handles this by splitting the pane horizontally and moving the tab into the new right pane
- **Split down** — same, with `"down"` and a vertical split

The existing "Open in new window" entry is unchanged; it still creates a `DetachedWindow`.

**Pane auto-removal**

- When a pane's tab count reaches zero (last tab closed or dragged elsewhere), the pane calls `on_pane_empty` on its owning `SplitView`
- The `SplitView` removes the empty pane and promotes the surviving sibling; if the root pane becomes empty there is nothing to promote — Host falls back to showing a single empty `TabManager`

**Drag-to-split**

- Dragging a tab into the outer 25% of any pane's content area shows a translucent blue overlay indicating a split zone (right, left, down, up)
- Releasing in a split zone creates the split and places the tab in the new pane
- Dragging to the center of a pane shows a full-pane overlay; dropping there adds the tab to that pane without splitting
- If a pane has only one tab, dragging it over its own pane shows the center overlay (no split possible)
- Tab bar insertion indicator shown alongside the center overlay to preview where the tab will appear
- Parent sash positions are preserved when performing nested splits (e.g. splitting the right pane vertically no longer shifts the left pane's width)

**Cross-window drag-to-split**

- Drag-to-split works across Host and DetachedWindows in both directions
- `DetachedWindow` is now wrapped in `SplitView` — same split, drop zone, and focus behaviour as the Host
- `SplitView._registry` (class-level list) enables cross-window zone detection; all registered SplitViews are checked during a drag
- Z-order aware: when windows overlap, only the frontmost window at the cursor position shows drop zones (uses Tk `wm stackorder`)
- Target window is lifted to the front as soon as the cursor enters its non-overlapping area during a drag; overlapping areas respect stacking order

**Focus-aware tab styling**

- Active tab in the focused pane is shown in a brighter grey; active tabs in unfocused panes are dimmer
- When a window loses OS focus (`<FocusOut>`), all pane focus indicators dim; they restore on `<FocusIn>`
- `SplitView._global_focused_pane` tracks the last-focused pane across all windows (Host and DetachedWindows)

**Global focus tracking**

- Clicking any widget inside a pane (buttons, entries, etc.) sets focus to that pane via a toplevel-level `<Button-1>` binding that walks the widget tree
- `Host._open_tab()` uses `SplitView._global_focused_pane` to open new tabs in the correct pane, even when the call originates from a DetachedWindow
- `Host.open()` only raises the Host window if the tab was opened there; if the tab was opened in a DetachedWindow, that window is raised instead

**Menu bar fixes**

- `HostMenu.set_screen_items()` now replaces shared cascades in-place (via `entryconfigure`) when the label matches an existing shared cascade, preventing duplicate File/Edit/View/Tools menus
- `HostMenu.clear_screen_items()` restores the original shared cascade menus
- `HostMenu.reset_overrides()` called on tab deactivate to prevent stale overrides from carrying over

`Host` **changes**

- `self.TabManager` replaced by `self._split_view: SplitView`; `TabManager` property returns `self._split_view.focused_pane` as a drop-in for the single-pane API
- `Host.open()` opens new tabs into the globally focused pane (may be Host or DetachedWindow)
- `Host._get_all_tab_names()` walks the full `SplitView` tree rather than a single `TabManager`
- Activate/deactivate/menu/title callbacks wired to all panes; focused pane arbitrates which tab drives `HostMenu` and the title bar
- `Host._on_tab_detach` and `Host._on_tab_popout` resolved through the originating pane's `TabManager`
- `Host._on_tab_split` handles within-pane splits, cross-pane splits, center drops, and cross-window drops

`DetachedWindow` **changes**

- Content area now wrapped in `SplitView` (was bare `TabManager`) — supports splits, drop zones, and focus tracking
- `tab_manager` property returns `self._split_view.focused_pane`
- `_on_tab_split` mirrors Host's implementation (within-window, cross-window, and center drops)
- `_on_close` iterates all panes in the SplitView tree, not just the focused pane

`TabBar` **changes**

- `on_tab_split: callable | None` — new callback `(name: str, direction: str, target_pane=None)`
- `on_drag_zone: callable | None` — new callback for drag-to-split zone detection during motion events
- Right-click menu gains "Split right" and "Split down" entries that fire `on_tab_split`
- Drag motion checks all registered SplitViews for drop zones when cursor is not over any TabBar
- Focus-aware `_tab_bg()` returns different colours based on pane focus state

---

### 0.4.3.1 Patch — Screen Splitting Fixes

- Fixed broken aspects of screen splitting introduced in 0.4.3

---

### 0.4.4 Tab Bar Enhancements, Installer Update & Integrity

**Tab bar enhancements**

- Tab bar position — top, left, bottom, or right
- Maximum simultaneous open tabs — enforced when opening new tabs
- Close confirmation — warn when closing a tab with unsaved state (requires `has_unsaved()` hook)
- Multiple tabs of the same screen — already implemented via `_unique_display_name()` (`Name (2)`, `Name (3)` suffixes); verify behaviour holds correctly with split layouts introduced in 0.4.3

**Update-in-place / patch installer**

- Installer detects an existing installation at the target path by reading `.VIS/install_log.json`
- Compares archive checksums against installed files and only extracts changed or new files
- Preserves user-modified files (e.g. settings) unless explicitly overwritten
- Significantly reduces install time for updates compared to a full reinstall

**Rollback on failure**

- If extraction fails mid-install, the installer cleans up all partially extracted files from the current run
- If updating an existing installation, the previous state is restored from a temporary backup created before extraction began

**Verify installation**

- Post-install integrity check confirms all expected files are present and match expected sizes from the archive
- Can be triggered manually from the installer menubar or via `--Verify` in quiet mode

**Installer menubar**

- Installer GUI gains a menubar with an "Options" dropdown
- Options menu entries: "Run Uninstaller" (launches the uninstaller if installed), "Verify File Integrity" (runs the verification check against `install_log.json`)

---

### 0.4.5 Installer Polish *(absorbed into 0.4.6)*

Implemented in-tree but not released as its own PyPI version. These features ship as part of 0.4.6.

**License / EULA page**

- Optional installer page that displays a license agreement loaded from a `LICENSE` or `EULA.txt` file in the archive
- "I agree" checkbox gates the Next button; installation cannot proceed without acceptance
- Skipped automatically if no license file is present in the archive

**Silent progress output**

- In `--Quiet` mode, print a progress bar to stdout using `\r` carriage returns instead of one line per extracted file
- Shows current file, percentage, and installed/total size inline

**Custom installer icon**

- `project.json` gains an optional `metadata.installer_icon` field
- If set, `Release.release()` uses it for the installer executable instead of the default app icon
- Falls back to the app icon if not specified

---

### 0.4.6 Screen Groups, Partial Installs & Missing-Screen Banner

*Released — absorbs every feature from 0.4.5.*

**Screen groups**

- `project.json` gains a `release_info.groups` block; each group maps a label to a `{description, screens: {screen_name: {default: bool}}}` entry.
- A screen belongs to at most one group; ungrouped screens continue to render as individual checkboxes (current behaviour preserved).
- Group rows in the installer render as a checkbox + label + right-side expand arrow. Expanding a group reveals indented child checkboxes with per-screen version labels.
- Clicking a group master toggles every child on or every child off (defaults only set the initial state). Tri-state (`alternate`) is shown when a group has a mix of checked/unchecked children; likewise for the top-level "All".
- Groups with no standalone-screen child actually present in the archive are hidden from the GUI — tabbed screens ship with the Host and cannot be toggled independently at install time.

**Per-screen dependencies**

- New schema: `Screens.<name>.requires: list[str]`, `suggests: list[str]`, and `warn_message: str|null`.
- On installer Next click the selected set is cross-checked; unmet `requires` trigger a 3-button dialog (Yes = auto-add + continue, No = continue anyway, Cancel = stay). Unmet `suggests` and required screens that aren't in the archive at all use a simpler OK/Cancel dialog. `warn_message` is folded into the dialog body.

**Partial install — developer-side subset release**

- `vis release -Groups <A,B>` builds an installer containing only the union of screens in the listed groups.
- `vis release -Screens <X,Y>` builds an installer containing only the listed screens. The two flags may be combined.
- The Host is always included. Excluded screens are never compiled and their entries are pruned from the archived `project.json`. Empty groups are dropped from the pruned schema.

**Quiet-mode group expansion**

- `installer.exe --Quiet <group_name>` expands the group into its default-selected members before running the existing archive-matching logic.
- A group containing at least one tabbed screen implicitly pulls in the Host (tabbed screens ride inside the Host exe).

**install_log.json**

- Each screen record in the log now carries a `"group"` field (the group name, or `null` for ungrouped / Host). Consumed by the runtime missing-screen detector.

**Runtime missing-screen handling**

- `Host.open()` now calls `VIStk.Structures.is_screen_installed(name)`before routing. When the binary is not present in the current installation, it shows an inline warning banner in the active `InfoRow` (via the new `InfoRow.show_banner(text, duration_ms, level)`) instead of silently failing.
- `is_screen_installed()` reads `.VIS/install_log.json` first and falls back to a filesystem probe for `.Runtime/<name>.exe` or `Screens/<name>.pyd`. Always returns `True` in dev mode (non-frozen).
- The banner uses the screen's `warn_message` when available; otherwise a generic "X is not installed. Reinstall and select it to enable this feature." string.

**CLI additions**

- `vis group add/remove/assign/unassign/default/list` — manage groups in `project.json`.
- `vis release -Groups A,B -Screens X,Y` — subset release.
- `vis edit <screen> requires "A,B"` / `suggests "C"` / `warn_message "…"`— list-typed attrs accept a comma-separated value; `warn_message`accepts a plain string or `none`/`null`.

**Absorbed from 0.4.5**

The License/EULA page, `\r` quiet-mode progress bar, and `metadata.installer_icon` land as part of this release.

---

### 0.4.7 Tab Identity Refactor

*Released.*

**Identity module**

- New `VIStk/Objects/_Identity.py` provides `new_id()`, a monotonic integer allocator used for every tab, pane, and window.
- IDs are process-unique but **not** persisted across runs; persistence (for features like "remember open tabs on restart") is out of scope.

**Tab IDs**

- `TabManager.open_tab(name, ...)` now returns the new `tab_id: int`(was `bool`) — hold this to address a specific instance.
- `TabManager._tabs` is keyed by `tab_id` (was the display label); each entry carries its own `display_name`, `base_name`, and `tab_id`.
- `TabManager` public methods (`close_tab`, `focus_tab`, `has_tab`, `force_refresh_tab`, `set_tab_info`) accept **either** a `tab_id`(`int`) or a display label (`str`). Label lookups are non-deterministic when duplicates exist.
- `TabManager.active` is now `int | None` (was `str | None`); use the new `TabManager.display_name(tab_id)` helper to resolve back to a label.
- `TabManager` ⇄ Host callbacks now pass `tab_id` instead of the display name: `on_tab_activate(tab_id, module)`, `on_tab_deactivate(tab_id | None)`, `on_tab_popout(tab_id)`, `on_tab_detach(tab_id)`, `on_tab_refresh(tab_id)`, `on_tab_info_change(tab_id, info)`, `on_tab_split(tab_id, direction, target_pane)`.
- `TabBar._tabs` is keyed by `tab_id` with the label stored in `entry["label"]`; `update_tab_label(tab_id, new_label)` replaces it.

**Pane and window IDs**

- `TabManager` gains `self.id: int` at construction.
- `_SplitNode` gains `self.id: int` so `SplitView._pane_parents` is now keyed by `.id` instead of Python's `id(...)` — stable across the object's lifetime, no risk of address reuse collisions.
- `DetachedWindow` gains `self.id: int` (currently used only for debug/logging; no lookups yet).

`SplitView.remove_pane` **focus restore — the bug fix**

- Before removing a pane, the SplitView records which `tab_id` was focused in the surviving pane subtree.
- `_snapshot_subtree` / `_rebuild_from_snapshot` preserve each tab's `tab_id` across destroy-and-rebuild by passing the original ID through the new `TabManager.open_tab(..., tab_id=...)` kwarg.
- After the rebuild the SplitView finds the new pane that now owns the recorded `tab_id` and restores focus there. Previously focus fell back to the first pane in left-to-right order, which failed when multiple panes held tabs with the same base name.
- `SplitView.find_pane_for_tab(tab_id)` replaces the former name-based helper.

`Host`

- `_find_tab_by_base(base_name)` now returns `(tm, tab_id)` instead of `(tm, display_name)`.
- `_get_all_tab_names` → `_get_all_tab_labels` (collects labels for `_unique_display_name` only; internal tracking uses IDs).
- `_open_counts` retired — tab IDs make multi-instance tracking trivial; label collisions stay a UX concern only.
- `Screen.close()` routes through the new ID-based `close_tab(tab_id)`.

**IPC**

- The original 0.4.7 scope mentioned `__VIS_CLOSE__` IPC. IPC is not being reintroduced — in-process `_HOST_INSTANCE` singleton stays the only navigation path. If IPC ever comes back it will use IDs natively.

**Out of scope**

- UUIDs for cross-process persistence — deferred to 0.6.X application settings when "remember open tabs" lands.
- Deregistering stale TabManager references from `Host.registered_tab_managers` / `DetachedWindow.tab_managers` after `remove_pane` — pre-existing bookkeeping leak, not part of this refactor.

---

### 0.5.0 VIS Widgets, Help Button & Popup Polish

**Released.** Adds general-purpose widgets, a one-line Help-button hookup, standard confirmation dialogs, and a flicker-free popup centring helper.

**VIS Widgets** — all exported from `VIStk.Widgets`:

- `Tooltip` — hover tooltip bound to any widget; `text` may be a `str` or zero-arg callable for state-dependent tooltips; cleans up its `after` callback on widget destroy
- `CollapsibleFrame` — frame whose body is hidden under a header button; pack children into `cf.body`; `cf.expanded_var` is a shared `BooleanVar`
- `AutocompleteEntry` — `ttk.Entry` with a filtered dropdown `Listbox`; `values` may be iterable or callable; `match="prefix"` (default) or `"contains"`
- `DateEntry` — entry + calendar-picker popup, no third-party dependencies; `get()` returns `date | None`; invalid manual input reverts on focus-out

**Confirmation dialogs:**

- `confirm(parent, *, title, message, yes="Yes", no="No") -> bool` — two-button Yes/No
- `confirm_discard(parent, *, title=None, message=None, name=None) -> "save" | "discard" | "cancel"` — three-button Save / Discard / Cancel; closing the window or pressing Escape returns `"cancel"`
- Both are modal, transient, and centred via `WindowGeometry.center_on` (no flicker)

**Help button & per-screen** `docs` **URL:**

- `HostMenu.add_project_command(label, command)` — adds a clickable leaf entry directly on the menubar (not a cascade); persists across all tab changes

- `Screen.docs: str | None` — per-screen URL field on `project.json` `Screens.<name>.docs`

- `Project.default_docs: str | None` — project-wide fallback (`defaults.docs`)

- `Project.resolve_docs_url(screen_name=None)` — runs the resolution chain (per-screen → project default → `None`)

- `Project.active_screen_name` property — returns the active tab's `base_name` (resolved via the 0.4.7 tab IDs)

- `VIStk.Objects.open_active_screen_docs()` — looks up the active screen's URL and hands it to `webbrowser.open`; returns `True` on dispatch

- `VIS docs` CLI:

  ```
  VIS docs set <screen_name> <url>
  VIS docs set --default <url>
  VIS docs clear <screen_name>
  VIS docs clear --default
  VIS docs list
  ```

- `VIS add screen` scaffolder writes `"docs": null` so the field is discoverable

- URLs are passed verbatim to `webbrowser.open` — no path normalisation; authors write fully-qualified URLs

**Popup flicker fix:**

- `WindowGeometry.center_on(window_ref)` — performs the canonical centre-on-parent math inside a `withdraw()` / `deiconify()` wrap and uses `update_idletasks()` (layout-only) instead of `update()` (which also processes the map request); the popup is never drawn at the OS default position
- Existing `setGeometry` is unchanged — no behavioural change for root-window callers
- `objects.rst` "Center a popup on its parent window" example updated

**Out of scope (deferred):**

- **Project Upgrade Tool** (`VIS upgrade`) — moved to 0.7 (already titled "Defaults & Navigation, update tools")
- **Color palette feature** — tracked separately for a later 0.5.x or 0.6.x
- `is_dirty` **auto-generated** `on_quit` — `confirm_discard` covers the manual case; the auto-wrapper can land later without an API break

### 0.5.1 Release Pipeline & Host Runtime

**Released.** Hardens the cross-platform release toolchain, flattens the install layout, and wires `loop()` into the Host's update path. No new public API.

- **Per-platform C compiler selection (#83):** forces MSVC on Windows so Nuitka doesn't fall back to its bundled zig toolchain (fixed the `init_fs_encoding` / `marshal data too short` launch crash, #35).
- **Pre-flight checks (#84, #88):** `Release._check_compiler()` / `_check_tools()` run before any compilation and abort with the exact install command when MSVC / gcc / pip / nuitka / pyinstaller are missing. The old per-release `pip install --upgrade` pass is gone.
- **Per-flag Nuitka build cache (#91):** `dist/` becomes deliverables-only; Nuitka's `.build/` / `.dist/` move to `build/<pendix>/`, so `-f Windows` and `-f Linux` builds no longer stomp each other's caches.
- **Dropped the PyInstaller launcher shims (#36, #37, #105):** Host and screen binaries stay at the install root; `VIStk/Structures/Launcher.py` deleted as dead code. ~30 MB smaller per install.
- **Uninstaller actually uninstalls (#34):** schedules a self-deleting `.bat` in `%TEMP%` that clears every directory at the install root except `Settings/`.

---

### 0.5.5 Outside Installable Media (OIM)

Lets a project ship non-VIStk installable media (e.g. a COM-registered SolidWorks/.NET add-in) *inside* the same installer, surfaced as an opt-in install choice with a developer-supplied post-extract script.

**Folder convention** (`<project>/OIM/<name>/`, no `project.json` registration — discovered like `commands/`):

- `manifest.json` *(optional)* — `label`, `description`, `default` (default `false`), `required` (default `false`).
- `media/` — the payload; staged into the install dir, then the script installs it.
- `icon/<image>` — the checkbox icon shown in the installer.
- `script/install.py` *(optional)* — run **in-process** in the installer's interpreter after the entry's media is extracted.
- `script/uninstall.py` *(optional)* — persisted to `runtime/.VIS/oim/<name>/` and run by the Uninstaller on a full uninstall.

**Release pipeline**

- `Release.clean()` copies `OIM/` to the install **root** of the build (`self.final/OIM/`, not `runtime/`) so it rides into `binaries.zip` via `root_dir=self.final` while staying out of the host-selected `runtime/` catch-all. `VINFO.p_oim` added as the canonical path.

**Installer**

- OIM entries are discovered by scanning the appended archive for `OIM/<name>/…` and rendered as `kind:"media"` rows under an **Additional Software** header on the installables page; required entries render checked + disabled, optional default to off. Integrated into the master **All** / tri-state accounting (required entries excluded so *All* can still reach fully-off).
- Selected media are handled by `_install_oim()` (shared by GUI and `--Quiet`): stage → exec `install.py` → on success persist `uninstall.py` + record in `install_log.json` (`"oim"` array, merged on repair) + delete the staged folder; the empty `OIM/` root is then removed. A failing script logs to `vis_installer.log`, is surfaced in the status line, and **never** rolls back the committed app install.
- Script execution is **in-process `exec()`** (the frozen installer can't shell out to a system Python, and `sys.executable` is the installer). Scripts receive `INSTALL_ROOT`, `RUNTIME_DIR`, `MEDIA_DIR`, `OIM_NAME`, `APP_TITLE`, and a `log()` callable, inherit the installer's `--uac-admin` elevation, and must be idempotent (re-run on every install/repair).
- `--Quiet` selects required media always, all media on a bare `--Quiet`, and named media otherwise.

**Uninstaller**

- `run_oim_uninstall()` execs each recorded `uninstall.py` (same in-process model + context) **before** the file sweep, on a full uninstall only — closing the orphaning gap for media that registers state outside the install dir (COM/regasm, GAC, plugin folders).

---

### 0.6.0 Application Settings, v-Prefixed Widgets & Autocomplete Fixes

Per-project application settings stored in `.VIS/settings.json`, accessed via `Project.Settings`, surfaced through a built-in tabbed Settings window.

**Storage & API** — `VIStk/Structures/_Settings.py`

- `ProjectSettings` — `project.Settings.get(key, default)` / `.set(key, value)` / `.save()`, backed by `.VIS/settings.json` (new `VINFO.p_settings` path; `Project.Settings` attached in `Project.__init__`).
- `get` resolution order: stored override → explicit `default` arg → framework `DEFAULTS` table → `None`.
- **Default file materialized** — a full `settings.json` (every key at its default) is generated at `VIS new` scaffolding and on first Host launch (`ProjectSettings.ensure_file()`, idempotent — never clobbers an existing file), so all options are visible and hand-editable. In memory only genuine overrides are tracked (`reset()` / `in` mean "explicitly customised"); `save()` writes the complete resolved set back. A missing or corrupt file falls back to defaults without crashing. All `DEFAULTS` values are immutable (no shared-reference mutation).
- Also `effective()` (full resolved map, for the UI), `reset(key)`, `__contains__`, and a `dirty` flag — the Host skips the shutdown write when nothing changed.
- Saved automatically on Host shutdown via both the `quit_host` and last-window-close paths. The shutdown capture commits **only after** every window has closed without veto, so a vetoed quit leaves settings untouched.

**Window & display**

- `window.default_width` / `default_height` / `default_align` (center + 8 compass points) / `min_width` / `min_height` applied to the session's first window.
- `window.remember_geometry` — capture the primary window's size + position on close, restore it on next launch.
- `window.fullscreen_on_launch` — open the first window maximized.

**Host & startup**

- `host.start_with_os` — toggles the Windows startup-registry entry (`_register_startup` / `unregister_startup`), reconciled on Save. Disabled (and not persisted over) on non-Windows.
- `host.remember_tabs` — record the open screens on close and reopen them on next launch. The `max_tabs` limit is bypassed during restore so a remembered session isn't truncated; screens no longer present in the project are dropped silently (no missing-screen banner).

**Appearance**

- `appearance.font_family` / `appearance.font_size` applied at launch to Tk's named fonts (`TkDefaultFont`, `TkTextFont`, `TkMenuFont`, `TkHeadingFont`, `TkFixedFont`), which default and ttk widgets inherit.
- `appearance.color_scheme` — stored placeholder for the future styles system (no effect yet).
- Live re-styling of already-open windows is deferred to **0.6.2**.

**Notifications**

- `notifications.enabled` (stored; consumed by the 0.9 Toast widget) and `notifications.duration_ms` — the latter is now the default duration for `InfoRow.show_banner` when a caller omits it.

**Settings UI** — `VIStk/Widgets/_SettingsWindow.py`

- Modal, tabbed (`ttk.Notebook`) window opened from a framework-provided **HostMenu → Settings** entry present on every window. **Save** / **Cancel** / **Restore Defaults**; controls seeded from `effective()`; Save rejects negative / non-numeric numeric input.
- `host.register_settings_panel(name, setup_fn)` — apps contribute their own tabs; `setup_fn(parent_frame)` builds into the tab body (mirrors a screen's `setup`). A panel that raises shows an inline error rather than a blank tab.

**Scope notes**

- The spec's **tray** items — start-minimized-to-tray and a tray Settings entry — were dropped: the 0.5.3 always-Host refactor removed the system tray, so the Host now lives only as long as its windows. The stale tray documentation has been corrected.
- Remember-open-tabs is a **screens-only** restore: the open screens reopen as tabs in one window; split-pane layouts and multiple windows are not reconstructed.
- Window-size settings apply to the session's primary window; drag-detached / popped-out windows keep the default size.

---

**v-Prefixed Widgets** *(drafted as 0.6.2; folded into the 0.6.0 release)*

A family of `v`-prefixed widgets in `VIStk.Widgets` that subclass the **classic** tk widgets (so per-instance `bg`/`fg`/`font` work — ttk can't) and (1) inherit visual properties from their parent by default and (2) optionally render rounded corners. They consolidate the rounded "pill / chip / card" pattern that callers otherwise hand-roll per screen with Canvas polygons. (Issue #187.)

**`vWidget` base** — `VIStk/Widgets/_vWidget.py`

- A pure mixin (subclasses `object`, never `tk.Widget`), combined with a native widget via multiple inheritance: `class vLabel(vWidget, Label)`. `vWidget.__init__` runs first in the MRO — computes inheritance, pops the rounded kwargs — then cooperative `super().__init__()` creates the underlying Tcl widget exactly once. A `vLabel` is genuinely both a `vWidget` and a `tk.Label`.
- **Parent inheritance** — each subclass sets `_INHERIT` (e.g. `("background","foreground","font")`); any of those the caller omits are filled from the parent at construction. Explicit options always win. Reads classic parents via `cget` and ttk parents via `Style().lookup(winfo_class(), …)` (the "f_steps trick", with a `SystemButtonFace` fallback). Snapshot at construction; `refresh()` re-pulls on demand.
- **Rounded corners** — opt-in via `radius` (`0` → a plain native widget, no extra machinery). The classic widgets are always rectangular, so the rounded look is built from an anti-aliased PIL rounded-rectangle image (`rounded_pil_image`, 4× supersampled, Lanczos-downscaled) regenerated on `<Configure>`; corners are painted with the parent background so they blend on a solid-colour parent. Colours resolve through `winfo_rgb`, so every Tk colour name works (`greyNN`, hex, `SystemButtonFace`). Optional `outline` / `outline_width` / `corner_bg`. **Two concrete strategies** override the base `_prepare_rounded` / `_render_rounded`: leaf widgets round via `RoundedLeaf` (corner-tile overlays over a solid bg — leaves the native image slot free), and containers via `RoundedContainer` (a lowered background label + child insetting). The base's own `_prepare_rounded`/`_paint` (fill into the image slot) remain only as a generic fallback.
- **`radius_style` — pixel *or* percentage radii.** `radius` has always been a pixel value, which is the right default but can't express "always fully round" on a widget whose size isn't fixed. Every rounded v-widget (`vLabel`, `vButton`, `vFrame`, `vLabelFrame`, `vImage`) now takes `radius_style`: `"pixels"` (default, unchanged behaviour) or `"percent"`, where `radius` is read as a percentage of the **maximum round** — half the short side — so `radius=100, radius_style="percent"` is a full pill/circle, `50` is half that. Spellings normalise (`"px"`, `"percentage"`, `"%"`, case-insensitive); an unrecognised value degrades to `"pixels"` rather than raising mid-render. The radius is resolved by `effective_radius(radius, style, w, h)` (exported) from the **live** size inside every render path, so it is re-bound on each `<Configure>` and a percentage radius stays correct through resizes — including `vFrame`/`vLabelFrame`, whose content inset (`Layout.margin`) follows the radius actually drawn, and `vImage`, which resolves against the *rendered* image. The result is always clamped to half the short side, so a radius can never exceed what the widget can show (this also replaces the ad-hoc `min(radius, w//2, h//2)` clamps that were duplicated across the render paths).
- **Runtime recolour** — `configure()`/`config()` repaints the rounded corners live when a paint-affecting option changes (`_REPAINT_OPTS`, default `bg`/`background`; `vButton` adds `state`), so runtime recolouring, hover and disabled states are reflected in the corners. (Leaf widgets size to their native content like a normal Label/Button — no placeholder-image pixel-sizing trick.)
- **Clobber-proof resize repaint** — the `<Configure>` repaint is installed on a dedicated bindtag (`_RENDER_TAG`) routed through one class-level dispatcher, so a caller's own `widget.bind("<Configure>", fn)` *without* `add="+"` (e.g. wiring up `fUtil.autosize`) no longer silently replaces it and leave the widget rendering square.
- **Native `image` / `compound` in rounded mode (#188) — `RoundedLeaf`, two modes.** A classic Label/Button has **one** image slot, and the rounded fill and a caller's `image=` both want it — so the leaf mixin (`VIStk/Widgets/_vLeaf.py`) picks the mechanism that can actually satisfy each case:
  - **Fill mode (default — no caller `image=`).** The fill is painted *into* the image slot with `compound="center"`; the widget's text is its own content and is drawn **over** the fill, so it is never covered. Works at **any** radius — including a true circle (`radius` = half the short side) — and reproduces the `outline` exactly. This is the proven path and covers the vast majority of v-widgets.
  - **Tile mode (the caller passed `image=`).** The slot is left to the caller's image, so `image` / `compound` / `anchor` behave **exactly like native tkinter** (icon beside/above text, no overlap — previously the fill stole the slot and forced `compound="center"`, drawing text *over* the icon). The corners are rounded by four `r`×`r` **tiles**, each an exact crop of the same `rounded_pil_image`, plus thin **edge strips** carrying the outline along the straight edges. Strip thickness is *measured* from the rendered image (`_border_band`) rather than assumed to be `outline_width`: the outline is supersampled then Lanczos-downscaled so it bleeds wider than `outline_width`, and fixed-`ow` strips clipped it, leaving a broken/vanishing border. Caveat: the tiles are opaque, so at large radii they swallow content (at `radius` = half they cover the whole widget) — large radii / circles therefore need fill mode, i.e. no caller `image=`.

  Hover (`active_fill`) and `disabled_fill` recolour the widget's real `bg` in both modes (the fill / tiles follow on the forced repaint); in tile mode the tiles forward clicks and hover so the rounded corners stay clickable. Removes the old glyph machinery (`_glyph_to_pil` / `_composite_glyph` / the `image=` interception in `configure`). Containers (`vFrame`/`vLabelFrame`) round via `RoundedContainer` (a lowered background label) and are unchanged.
- `make_rounded_image(...)` is exported for direct use; `vWidget` is exported so callers can build further v-widgets.

**`vLabel`** — `VIStk/Widgets/_vLabel.py`

- `class vLabel(RoundedLeaf, vWidget, Label)` — inherits `bg`/`fg`/`font`. Rounded mode uses `RoundedLeaf`: text-only labels paint the fill in-slot (text drawn over it — any radius, circles included), and a caller `image=` switches to tile mode so `image`/`compound`/`anchor` behave exactly like a native `Label`. Drop-in for `tkinter.Label` at `radius=0`.

**`vButton`** — `VIStk/Widgets/_vButton.py`

- `class vButton(RoundedLeaf, vWidget, Button)` — inherits `bg`/`fg`/`font`; `command`/`invoke()` and all native button options pass through, including native `image`/`compound` (icon beside/above text) when an `image=` is given. Rounded mode flattens the relief (`relief="flat"`, `overrelief="flat"`), shows a hand cursor, and rounds via `RoundedLeaf` (fill in-slot for text-only chips/pills/circles; corner tiles when the caller supplies an image). An optional `active_fill` recolours the button on hover (`<Enter>`/`<Leave>`) and `disabled_fill` + `configure(state="disabled")` greys it, swaps the cursor, and gates the click (native `state` already blocks `invoke`) — in tile mode the corners follow the recolour and forward clicks/hover so they stay live. Drop-in for `tkinter.Button` at `radius=0`.

**`vFrame`** — `VIStk/Widgets/_vFrame.py`

- `class vFrame(RoundedContainer, vWidget, LayoutFrame)` — keeps the `.Layout` helper; inherits `background` only (Frames have no fg/font). The frame's `bg` is the **fill**; rounded mode draws one anti-aliased rounded rectangle (fill + optional `outline`) onto a *lowered* background `Label`. Two layers keep the corners clean:
  - **Inset every child (all geometry managers).** A Tk child is an opaque rectangle with no per-widget transparency, so a child that reaches a rounded corner squares it off. `vFrame` insets **every** child by `ceil(radius·(1 − 1/√2))` ≈ `0.293·radius` (size-aware as the corner clamps on small frames), regardless of how it was placed: `.Layout.cell`, plain relative `place`, `pack`, or `grid` (the caller's own `padx`/`pady` is preserved via a one-time captured base). The inset is **invisible** when the child shares the frame's `bg` (the fill reads as continuous to the edge — the inherited default). Pass `inset=` (or set `.Layout.margin`) to pull content further in, or `0` for none.
  - **Sub-pixel corner patch (drawn on the child).** The inset is whole-pixel, so a child's corner can still land a fraction of a pixel proud of the border — its *fill* then shows where the *outline* (or corner background) should be, notching the border. That can't be repainted on the frame (the border is on the lowered image *behind* the child, which covers it at that pixel), so the patch is drawn **on the child**: a ~1px `Label` at the child's own corner, above its content, showing an exact crop of the border image for that spot (outline colour where the outline is, corner-blend colour beyond). It is sized to the *actual* overhang past the fill arc (`r − outline_width`), so it never reaches the child's text, and only the corners a child actually occupies are patched (`_refresh_corner_marks`).

  Drop-in for `LayoutFrame` at `radius=0` (no inset, no painting). Children added at runtime are picked up on the next resize, or immediately via `refresh()`. (Corner blending assumes a solid-colour parent.)

  *History:* an earlier build floated **opaque, radius-sized** corner pieces over content, which covered child text at the corners; it was replaced by insetting all children. This revision adds the tiny per-corner patch back — but minimal (≈1px, sized to the real overhang) and drawn *on the child above its content* rather than as a big overlay — to close the sub-pixel notch that whole-pixel insetting leaves on outlined frames.
- **`Layout.margin`** (`VIStk/Objects/_Layout.py`) — a uniform pixel inset on a `Layout`: every `cell()` (and `apply()`) shrinks away from the frame edges by `margin`, while inter-cell boundaries stay shared. Layered onto the relative geometry as a fixed pixel offset, so it stays correct on resize. Used by rounded `vFrame` to keep content clear of the corners.

**`RoundedContainer`** — `VIStk/Widgets/_vContainer.py`

- Shared rounded-corner machinery for the v-prefixed *containers* (`vFrame`, `vLabelFrame`), extracted so the two differ only by native base. Provides the lowered fill-image render, the size-aware inset of **every** child across all geometry managers, and the per-child sub-pixel corner patch. A container mixes it in *before* `vWidget` (`class vFrame(RoundedContainer, vWidget, LayoutFrame)`) so its `_prepare_rounded`/`_render_rounded` win the MRO; `_setup_container(inset)` is called from the host `__init__`. `vFrame`'s behaviour is byte-for-byte unchanged by the extraction (verified by the existing tests). A `_skip_child(child)` hook lets a subclass exclude children the machinery must not touch (the lowered background label, and `vLabelFrame`'s title).

**`vLabelFrame`** — `VIStk/Widgets/_vLabelFrame.py`

- `class vLabelFrame(RoundedContainer, vWidget, LabelFrame)` — a drop-in `tk.LabelFrame` (every native option/method works: `text`, `labelanchor`, `labelwidget`, `fg`/`font` for the title, `relief`, `bd`, …) with the v-widget conveniences. Inherits `background`, `foreground` **and** `font` (it has a title); carries a `.Layout` like `vFrame`. At `radius=0` it is an ordinary `LabelFrame`.
- **Rounded title, the hard part.** A `LabelFrame` lays children out in a *content area* below the title band, so a background image placed there (relative to the content area) misses the top/bottom border — only the side borders show. Rounded `vLabelFrame` instead floats the lowered fill image across the **whole** frame (placed with the measured content-origin offset negated, `relwidth/height` cleared so `place()` doesn't double the size) and keeps the title on top by routing it through a **labelwidget**: an internal `Label` mirroring `text`/`fg`/`font` (created lazily when there's title text), or the caller's own `labelwidget`, lifted above the fill. Tk still positions it per `labelanchor`, so the title breaks the rounded border exactly like a native label. `configure(text=/fg=/foreground=/font=)`, `cget(...)` and `widget["text"]` transparently proxy to that title; `bg` changes keep the title chip on-fill.
- Children are inset off the rounded corners by the shared machinery (the native title widget is excluded via `_skip_child`). The native rectangular border is flattened (`bd=0`, `relief="flat"`) so the rounded outline is the only chrome — a rounded box almost always wants an `outline`. Registered in `Widgets/__init__.py` and `_vtypes.py` (`_LabelFrameKw`).

**`vImage`** — `VIStk/Widgets/_vImage.py`

- `class vImage(vWidget, Label)` — an **image-only** widget (the mirror of `vLabel`'s "text with an optional image"). Loads through the existing `Objects/_VIMG.py` `VIMG` object, so `Project().p_images` resolution, the glob-prefix fallback and `absolute_path` behave exactly as everywhere else `VIMG` is used; `vImage` owns only the Tk rendering, so a single clobber-proof `<Configure>` handler refits instead of competing with `VIMG`'s own resize bind. Exposes the loaded `VIMG` as `.VIMG`, and `set_path(path, absolute_path=…)` swaps the source and repaints.
- **Inheritance** — `background` only (an image carries its own pixels; no fg/font). The inherited bg fills the aspect-ratio letterbox bars — and, in rounded mode, the transparent corners — so the image blends on a solid parent.
- **Fit** — default `fit=True` *contains* the image in the live widget size, re-fitting on resize (the `VIMG` "fill" behaviour). `size=(w, h)` contains it in a fixed pixel box; `fit=False` shows it at natural size. All modes preserve aspect ratio (contain, never distort).
- **Rounded corners** — opt in with `radius` > 0: an anti-aliased rounded mask (4× supersampled, multiplied into the image's own alpha so source PNG transparency is preserved) makes the corners transparent, so the widget's inherited `bg` shows through and re-blends on a `bg` change with **no** re-render. Optional `outline`/`outline_width` strokes the rounded edge. `round_image(img, radius, outline=…)` is exported for direct use. Drop-in image `Label` at `radius=0`.

**Native-option discoverability** — tkinter hides each widget's options behind `**kw` and only lists them in the `__init__` docstring, so `vButton(...)` gave callers no hint that `command`/`relief`/`anchor`/… are accepted. Both surfaces now expose them:

- **`help()` / REPL / Sphinx** — `vWidget.__init_subclass__` lifts the native option block straight from the tk base's `__init__.__doc__` (Label/Button "STANDARD OPTIONS", Frame "Valid resource names") and appends it to each v-widget's `__init__` doc at class-creation time. Authoritative and always in sync with the installed Tk.
- **Editor hover/autocomplete** — each `__init__` types `**kwargs: Unpack[_XKw]` (`VIStk/Widgets/_vtypes.py` `TypedDict`s mirroring `<widget>.keys()`), so Pylance/PyCharm list every native option next to the v-widget's own `radius`/`outline`/… params. The `Unpack`/`_vtypes` imports are `TYPE_CHECKING`-only (annotations are strings under `from __future__ import annotations`), so there's zero runtime cost and no new runtime dependency (`typing_extensions` is only needed by a type-checker running on Python < 3.11).

**Packaging** — `pillow` added to `pyproject.toml` dependencies (already used by `Objects/_VIMG.py`, previously undeclared).

**AutocompleteEntry Popup Scoping & Tracking** *(drafted as 0.6.3; folded into the 0.6.0 release)*

Two fixes to `AutocompleteEntry`'s suggestion popup (`VIStk/Widgets/_AutocompleteEntry.py`).

- **Popup scoped to its own window (#189)** — the suggestion popup was a borderless `Toplevel` pinned with `attributes("-topmost", True)`, which is *global to the desktop*: while suggestions showed it floated above **every** application, so any Alt-Tab / notification / focus race left an orphan-looking box over whatever app was now active. It is now `transient(top)` + `lift(top)` to its own toplevel — above its own window (and out of the taskbar) only, never over other applications. `overrideredirect` stays (borderless is right for a dropdown).
- **Popup tracks window move/resize** — the popup's geometry was computed once in `_show_popup`, so moving or resizing the parent window while suggestions were open left the popup stranded at stale screen coordinates. A `<Configure>` handler on the toplevel now re-runs positioning (extracted into `_position_popup`), keeping the popup glued below the entry and matching its width. Positioning is deferred to `after_idle` because a toplevel `<Configure>` fires *before* the geometry manager re-lays-out the entry — reading the entry width synchronously would use the pre-resize value.
- **Clobber-proof cleanup** — the `<Configure>` handler is routed through a per-instance private bindtag (`_AutocompletePopup<id>`) rather than a direct `top.bind(...)`, so hiding the popup removes only our own binding and can never clobber another `<Configure>` handler on the window (and sidesteps the Tk `unbind`-by-funcid behaviour that differs across versions). Mirrors the v-widget "clobber-proof resize repaint" approach above.

---

### 0.6.1 Native Menubar Images, Right-Aligned Entries & Separate Window Title-Bar Icon

Top-level `HostMenu` entries can now carry an **image on the real Windows menubar strip** and be **right-aligned** on it — Tk accepts `image=` on a menubar entry but the native Windows menu never rendered it, and Tk exposes no right-justify at all. The new private module `VIStk/Widgets/_MenuNative.py` patches the actual `HMENU` Tk built (ctypes/user32, `SetMenuItemInfoW`), after Tk builds it. Everything degrades gracefully off-Windows.

**`_MenuNative`** — `VIStk/Widgets/_MenuNative.py`

- `available()` / `menu_height()` — platform gate (Windows only) and the native bar height (`SM_CYMENU`, fallback 20).
- `pil_to_hbitmap(img)` / `delete_hbitmap(h)` — PIL image → 32bpp **premultiplied-alpha** top-down DIB section (PARGB), so the themed menu alpha-blends it cleanly (plain RGBA draws black halos).
- `patch(window, position, hbitmap=…, right=…)` — resolves the wrapper-window HWND via `wm_frame()` (not `winfo_id()`), read-modify-writes `fType` (`MFT_RIGHTJUSTIFY`) and/or sets `hbmpItem` (`MIIM_BITMAP`) by position, then `DrawMenuBar`. All VIStk menus are `tearoff=0`, so Tk entry index == native position. `current_hbitmap(window, position)` reads the patch back for cheap verification.
- Right-justify is a Win32 quirk worth knowing: it right-aligns the patched item **and every item after it**.

**`HostMenu`** — `VIStk/Widgets/_HostMenu.py`

- `add_project_command(label, command, image=None, compound=None, align=None)` — `image` may now also be a `PIL.Image.Image`: on Windows it is rendered natively on the bar (never handed to Tk); elsewhere it falls back to `ImageTk.PhotoImage` (reference kept alive on the menu), which the Tk-drawn X11 menubar renders. New `align="right"` right-justifies the entry natively (with or without an image; ignored off-Windows).
- `set_native_image(label, pil_image)` — swap an entry's bitmap in place via `SetMenuItemInfo` **without touching the Tk entry** (an `entryconfigure` would make Tk rebuild the native menu and drop every patch); frees the replaced `HBITMAP`. For live badges that re-render on state change.
- `refresh_native()` — re-apply every registered patch by each label's *current* index (labels that no longer resolve are skipped). Needed because **Tk rebuilds the native menu on every Tk-side mutation** and silently drops out-of-band patches — so every menubar-mutating method (`attach`, `set_project_items`, `add_project_command`, `clear_project_items`, `set_screen_items`, `clear_screen_items`, `build_shared_menu`, `apply_overrides`, `reset_overrides`, `restore_defaults`) now ends by scheduling one coalesced re-patch on `after_idle`; `<Map>` re-applies too, and `<Destroy>` frees all `HBITMAP`s. Public as an escape hatch for callers that mutate `menubar` directly.
- `native_menubar_supported()` / `native_menu_height()` — staticmethod delegates to `_MenuNative` so callers (e.g. PYWOM's user badge) can pick the native path and size their bitmap without importing the private module.
- **Ordering with a right-aligned entry** — since `MFT_RIGHTJUSTIFY` drags all subsequent items right, once any right-aligned entry exists the add paths (`set_project_items`, `set_screen_items`, `add_project_command`, `build_shared_menu`) insert new left-side entries *before* the leftmost right-aligned entry instead of appending; right-aligned entries themselves still append at the end.
- `Host.register_menubar_accessory` remains the path for **live widgets** at the menubar's right edge; its docstring now points static text/bitmap badges at the native path.

#### Separate Window Title-Bar Icon

A window's **title-bar (chrome) icon** and its **taskbar icon** can now differ. Windows keeps two icon slots per window — `ICON_SMALL` (title bar / alt-tab small) and `ICON_BIG` (taskbar) — but Tk's `iconphoto` fills both with one image, so previously they were always identical. VIStk now drives them independently; degrades to shared-image behavior off-Windows and when unconfigured.

**`Project`** — `VIStk/Structures/_Project.py`

- `d_window_icon` — new attribute read from `defaults.window_icon` in `project.json` (optional; `None` preserves prior behavior). The **only** project-level way to set the window title-bar icon. The taskbar icon remains `d_icon` (`defaults.icon`).

**`Screen`** — `VIStk/Structures/_Screen.py`

- `window_icon` — new attribute read from a screen's `window_icon` in `project.json` (optional). Overrides `d_window_icon` for the title bar **only when the screen owns a standalone (chromeless) window**. Tabbed screens share a chromed window that may host other screens, so their `window_icon` is ignored by design.

**`DetachedWindow`** — `VIStk/Objects/_DetachedWindow.py`

- `_load_icon` now fills the two slots separately: taskbar (`ICON_BIG`) via `iconphoto` exactly as before (screen `icon` for chromeless, else `d_icon`); title bar (`ICON_SMALL`) from `d_window_icon`, overridable by a chromeless screen's `window_icon`. Because `_load_icon` only receives a `screen_name` for chromeless windows, a tabbed screen can never repaint its shared window's icon — the constraint is structural, not a runtime check.
- `_apply_titlebar_icon(icon_name)` — Windows-only; resolves the wrapper HWND via `GetParent(winfo_id())` and sets `ICON_SMALL` with `WM_SETICON`. No-op elsewhere.
- `_titlebar_hicon(icons_dir, icon_name)` (module-level) + `_HICON_CACHE` — builds an HICON from any PIL-readable icon (`<icons_dir>/<icon_name>.*`, rendered to a small temp ICO and `LoadImageW`'d), cached process-wide so handles are built once and outlive the `WM_SETICON` call (Windows does not copy the icon).

---

### 0.6.2 Tab Styles

Developer-authored, user-selectable window chrome. The tab bar's colours and shape now come from a named **style** resolved against two orthogonal axes — colour **scheme** (light/dark) and a **`TabStyle`** preset — instead of hardcoded greys. Developers curate the looks; the end user picks from that menu in **Settings → Appearance → Tab style**. `classic` on the light scheme is byte-identical to the pre-styles bar.

**`VIStk.Styles`** — new package (`_palette.py`, `_tabstyle.py`)

- `Palette` — every chrome colour as a named role (`bar_bg`, `tab_active`, `tab_inactive`, `tab_hover`, `close_hover`, `separator`, `accent`, `tab_fg`, `tab_active_fg`, focused/unfocused/drag variants, …). `LIGHT` reproduces the historical greys exactly; `DARK` is a neutral dark scheme; `base_palette(scheme)` picks one.
- `TabStyle` — a look recipe: `indicator` (`none`/`underline`/`topline`), `separators`, `radius`, partial palette `overrides` (a `"$role"` value copies another resolved role so overrides stay scheme-aware), and an `accent` shortcut. `TabStyle.from_preset(base, …)` derives a new look from a built-in.
- `resolve(scheme, name) -> ResolvedStyle` — concrete `Palette` + render flags; never raises on bad input (unknown style → `classic`, unknown scheme → light).
- **Four built-in presets:** `classic` (grey fill cue + separators), `underline` (flat, accent bar under the active tab), `topline` (fill cue + accent bar on top), `pill` (fully-rounded accent capsule).

**`TabBar` — styling API** (process-wide class state; applies live to every open bar)

- `TabBar.setStyle(name)` — switch to one of the built-ins by name (`"classic"`/`"underline"`/`"topline"`/`"pill"`); raises `ValueError` for an unknown name.
- `TabBar.setPalette(*, bar=, tab=, selected=, text=, close=, selected_text=)` — recolour the active style live. Each argument is a Tk colour (name or hex); omitted ones keep their value. `bar` → strip bg, `tab` → unselected tab, `selected` → selected tab, `text` → label + ✕ colour, `close` → the ✕ close-button highlight, `selected_text` → the selected tab's text only. Overrides are **sticky**: stored in `_palette_overrides` and re-applied on top of every resolved style, so they survive a `setStyle` switch and the Host applying the user's saved pick at launch.
- `register_tab_style(name, style)` / `offer_styles(names, default=)` — author custom looks and curate the Settings menu (typically from `Screens/styles.py`).
- `set_tab_style(style, scheme=)` — the low-level apply used by the Host; accepts a registered name or a `ResolvedStyle`, layers the sticky `setPalette` overrides, and broadcasts to every bar in `_TABBAR_REGISTRY`.
- `apply_style(resolved)` — per-bar live recolour; rebuilds the tab widgets only when the corner radius crosses 0 (plain `Button` ↔ rounded pill), suppressing navigation callbacks so it fires no screen focus.

**Rendering**

- **Per-corner rounding** — `vWidget`/`vButton`/`rounded_pil_image` take a `corners=(tl, tr, br, bl)` tuple (PIL's `rounded_rectangle`). A pill tab is one capsule from two widgets: the label rounds its left end, the ✕ its right end (same fill, abutting). New `max_radius(w, h, corners)` clamps a one-sided capsule end to `height/2` (its two arcs stack vertically) instead of `min(w, h)/2`, so a narrow ✕ cap matches the wide label; `effective_radius` takes the corners too.
- **Active-tab geometry** — tabs fill the full bar height and butt flush to the left edge; the ✕ glyph is enlarged and its foreground tracks the label (white on the active pill, black otherwise).
- **Indicator timing** — the underline/topline accent bar re-places itself on `<Configure>` and retries until a freshly-packed tab has real geometry, so it shows on the launch tab and on newly-opened tabs without needing a click.

**Wiring**

- `Host` resolves `appearance.tab_style` × `appearance.color_scheme` on its first update (after `Screens/styles.py` is imported, before the first window); an unoffered pick falls back to the app default. `appearance.tab_style` added to `ProjectSettings.DEFAULTS`; **Settings → Appearance** gains a live "Tab style" dropdown.
- `Screens/styles.py` scaffold (and `Form.zip`) curates the menu and shows a commented custom-style example; `host.txt` imports it.

**Focus fix** — pane focus dimming now keys off window-level `<Activate>`/`<Deactivate>` instead of `<FocusIn>`/`<FocusOut>`, which fired on the toplevel whenever focus moved to a child widget — so the active tab stays highlighted while you work inside the window and only dims when another window takes focus.

**`DateEntry` popup flip** — the calendar popup now flips to open *above* the entry when opening below would spill past the bottom of the containing window (or screen) — e.g. a date field near the bottom of a form — so it opens up into the window instead of off the bottom edge. Falls back to below when there is no room above either.

---

### 0.6.3 Tab Labels, Single-Instance Windows & Rounded-Button Fixes

**Tab label replacement** — `set_tab_info(frame, info, replace=True)` makes the info string the *whole* tab label instead of a `"<screen name> — <info>"` suffix, for screens that already supply a self-identifying label (`"WO 21930"`) where the screen name would only repeat it.

- Threaded through `TabManager.set_tab_info(key, info, replace=False)` and stored per tab as `replace_label`; an empty info string always falls back to the screen name, so a tab is never blank.
- Affects the **visible label only** — `display_name` and `base_name` are untouched, so tab lookup, duplicate-label uniquification and per-tab namespace resolution are unaffected.
- `DetachedWindow` mirrors it in the window title: a `replace` tab titles as `"<project>: WO 21930"` rather than repeating the screen name.

**Chromeless windows honour `single_instance`** — `Host._open_chromeless()` now performs the same lookup `_open_tab()` does: a screen marked `single_instance` that is already open is focused, deiconified and raised instead of opening a second window. Chromeless windows still register their screen as a tab, so the existing instance is found.

**`VIS release` keeps package data files** — packages listed in `collect_packages` are now always directory-shipped rather than compiled to a single `.pyd`. Compiling them preserved the Python but dropped every non-`.py` file alongside it (Tcl scripts, `.dll`s, `cacert.pem`), which broke `tkinterweb` and `certifi` in released binaries.

#### Fixes

**Rounded `vButton` losing its shape on hover/press** — a rounded `vButton` could flip to a plain rectangle (no radius, no outline) and *stay* that way. Tk drives its own `active` state from Tcl — `tk::ButtonDown` runs `$w configure -relief sunken -state active` on press, and under X11/Aqua `tk::ButtonEnter` does it on plain hover — so Python's `configure()` never runs, the rounded fill / corner tiles are never repainted, and Tk paints the native **square** face using `activebackground`/`activeforeground`. Because the state only clears via `tk::ButtonUp`/`tk::ButtonLeave`, a drag that swallows the `<ButtonRelease-1>` (dragging a tab out of its bar) left the button stuck `active` — the rectangle was permanent, not a flash.

- `vButton._sync_active_colors()` mirrors the resting `bg`/`fg` onto `activebackground`/`activeforeground` in rounded mode, making Tk's active state visually inert; it is re-applied whenever the resting colours, the hover fill, or `state` change. A caller who passes either option explicitly keeps it (same "explicit wins" rule as `bg`/`fg`/`font` inheritance), `active_fill` is still the supported way to colour hover, and `radius=0` buttons are untouched.
- `TabBar` no longer passes `activebackground` to its **pill** tabs (it drives hover itself via `config(bg=…)`); the plain-`Button` styles still get the native hover colour.

**Rounded `vButton` stuck in hover between siblings** — `_maybe_unhover()` kept hover whenever the widget under the pointer had the hovered button's path as a string prefix, to cover the corner/edge tiles (which are children). Sibling paths collide under that test — `.!vbutton` is a prefix of `.!vbutton2` — so moving the pointer from one `vButton` straight onto another in the same parent left the first permanently in its `active_fill`, and `configure()` stops tracking `_v_rest_bg` while `_v_hover` is set, so it never recovered. Now matched on the `"."` child separator, and a widget destroyed between `<Leave>` and the idle callback no longer raises `TclError`.

---

### 0.6.4 Selectable C Compiler

`release_info.compiler` in `project.json` picks the C compiler Nuitka hands its generated code to. Previously the choice was hardcoded per platform — `--msvc=latest` on Windows, auto-detect elsewhere.

```json
"release_info": {
    "location": "./dist/",
    "hidden_imports": [],
    "compiler": "clang"
}
```

- **Windows** — `msvc` (default) or `clang`. `clang` adds `--clang` *on top of* `--msvc=latest` rather than replacing it: Nuitka's Windows clang support is clang-cl piggy-backing on the Visual Studio installation, so MSVC stays a hard requirement. MinGW64 gcc is deliberately not offered — it is a different C runtime, not just a different compiler, and a non-MSVC Windows toolchain is what produced the corrupt frozen-bytecode binaries in #35.
- **Linux** — `gcc` (default, no flag) or `clang` (`--clang`). **macOS** — `clang` (default, native, no flag).
- Omitting the key selects the platform default and emits exactly the flags the pipeline emitted before it existed, so existing `project.json` files build byte-for-byte identically.

**Pre-flight validation** — `Release._check_compiler()` now rejects an unsupported value (typo, or a platform mismatch like `msvc` on Linux) before any compilation starts, printing the accepted set for the current platform. On Windows, selecting `clang` additionally requires `clang-cl.exe` under the VS install's `VC/Tools/Llvm`. That second check earns its keep because the pipeline passes `--assume-yes-for-downloads`: without it, a selected compiler Nuitka cannot find becomes a silent toolchain download — the #35 failure mode again. The probe keys on `clang-cl.exe` by name, since a VS install can carry a `VC/Tools/Llvm` directory holding only `clang-format.exe` / `clang-tidy.exe` from unrelated components.

- MSVC discovery is factored out of `_check_compiler` into `_list_msvc()` / `_find_msvc()` (via `vswhere.exe`, still not `$PATH`), joined by `_find_clang_cl()` and `_print_clang_missing()`, which names the exact VS Installer component to add.

**Multi-install VS selection** — `_list_msvc()` ranks installations the way SCons (and therefore Nuitka's `--msvc=latest`) does: highest version first, then by product, where the richer product wins a version tie — Enterprise > Professional > Community > BuildTools. A machine carrying both a Community and a BuildTools 2022 install at the same version is the case that matters: vswhere lists BuildTools first, but Nuitka compiles with Community. Checking "is clang-cl installed *somewhere*" instead of "in the install Nuitka will pick" passes pre-flight and then dies in the Scons backend with `Visual Studio has no Clang component found at ...`.

- For the same reason `_find_clang_cl()` no longer falls back to `clang-cl` on `$PATH`. Nuitka derives the clang directory from wherever `cl.exe` resolved (`SconsUtils.addClangClPathFromMSVC`) and never consults `PATH`, so a standalone LLVM there is a false pass.
- When the selected install lacks clang-cl but another one has it, the error names both, states that Nuitka will not select the other, and prints the `setup.exe modify --installPath ...` line for the right one — "clang is installed" and "clang is installed where Nuitka looks" are different claims on a multi-install machine.

**Per-compiler build cache** — object files and Nuitka's compile cache are compiler-specific, so a non-default compiler builds under `build/<pendix>-<compiler>/` instead of `build/<pendix>/`. Switching between `msvc` and `clang` keeps both caches warm instead of forcing a cold rebuild each way, which also makes an A/B timing comparison measure the compiler rather than the cache. Deliverable paths (`dist/<pendix>/`) are unchanged — the compiler is a build detail, not part of the release name.

> Note: the first build after adding the key is a full rebuild regardless, since the new build root starts empty.

**Measured on PYWOM** (32 compilations, Windows, 36 cores) — clang beat MSVC on every C compile it touched: shared packages 33–67% faster (`urllib3` 72.6s → 23.7s, `VIStk` 138.8s → 48.2s), screens 28–37s → 12–14s each, Host 393s → 354s. A *cold* clang build still came in 6% under a warm MSVC one (13m57s → 13m7s), and with its cache warm it landed ~2 min lower again (~21% total). The one regression was `pywomlib` (256s → 287s), which also happens to bound its phase — it compiles a large third-party tree (`reportlab`, the `gcsa`/`google` stack) into a single `.pyd`, so the release total moves far less than the per-module numbers suggest.

---

### 0.6.5 Live Appearance Apply, Data Files for Compiled Packages, & Dynamic Menu Cascades

*In progress.* Deferred from 0.6.0. Apply appearance settings to **already-open** windows immediately when changed in the Settings window, instead of only on next launch — and give apps a way to define the palettes the user chooses between.

Still to land:

- Chrome beyond the tab bar reads the palette (`TabManager`, `SplitView`, `Host`, the Settings surface itself).
- Re-apply `appearance.font_family` / `appearance.font_size` live (walk the live widget tree / re-configure the named fonts and force a relayout).

#### Palette-driven widget theming

The palette drives **every widget**, not just the chrome. `VIStk/Styles/_theme.py` wraps `tkinter.BaseWidget.__init__` — the single seam every classic Tk widget passes through, carrying its real Tk class name (`"frame"`, `"entry"`, …) and the caller's own options — and offers each new widget the palette roles for its type.

Two rules keep it from fighting the app:

- **Explicit wins.** An option the caller passed is never touched, at construction or on a later palette switch. `bg=` and `background=` both count as explicit (the alias table resolves the spellings Tk accepts).
- **Only repaint what we painted.** Each widget records which options came from the palette and under which role; on a switch, a tracked option is updated *only if its current value still equals the outgoing palette's* colour for that role. A colour the app set by hand afterwards survives.

Painting happens immediately *after* construction rather than by injecting into the constructor's kwargs: a rejected option then costs one failed call instead of a widget that fails to exist. Options a Tk build rejects are recorded per widget class and never offered again. Nothing is mapped yet at that point, so there is no flash.

- Covers `frame`, `toplevel`, `labelframe`, `panedwindow`, `label`, `message`, `button`, `checkbutton`, `radiobutton`, `entry`, `spinbox`, `text`, `listbox`, `canvas`, `scale`, `scrollbar`, `menu`, `menubutton` — and the Tk root, which is built by `Tk.__init__` rather than `BaseWidget` and so is handed over explicitly via `Theme.adopt()`.
- VIStk's own widgets are undisturbed: they pass their colours explicitly (`TabBar`) or resolve them from their parent (`vLabel`/`vButton`/`vFrame`). Painting is defensive because the interception necessarily runs *inside* `BaseWidget.__init__` — before a `vWidget` subclass has finished its own `__init__`.
- `Project.excludeFromTheme(widget)` stops one widget following the palette, for a widget whose colours something else owns.

**ttk is a different animal, and the base theme is the developer's choice.** ttk widgets take no `bg`/`fg` at all — they arrive at the seam as `"ttk::frame"` and are skipped, then styled through `ttk.Style` from the same palette. How much of that lands is up to the theme, so `Project.setWidgetTheme(name)` / `appearance.ttk_theme` picks it, defaulting to the platform's own:

- **`vista`/`xpnative` (Windows default)** — `ttk.Frame` and `ttk.Label` follow the palette, so layout surfaces stay on-theme, but `Button`, `Entry`, `Combobox`, `Notebook` tabs, `Treeview` and `Scrollbar` are drawn by the Windows theme engine and ignore colour options. That is below Tk; no amount of interception reaches it.
- **`clam`/`alt`/`default`** — Tk-drawn throughout, so every ttk control takes the palette, at the cost of the native look.

`Project.widgetThemes()` lists what the Tk build offers. Classic `tk` widgets follow the palette under any theme.

**The shipped `light` palette now reproduces the Windows/Tk defaults exactly** — `SystemButtonFace` `#f0f0f0`, `SystemWindow` `#ffffff`, black text, the `#0078d7` shell selection blue — for the same reason its greys reproduce the pre-styles bar: turning widget theming on with the default palette must not restyle an existing app. A palette wanting softer text or a distinct button face declares it.

#### User-selectable palettes

A palette is an open **`name -> colour` mapping**, not a fixed schema. The names are the app's own, and widgets refer to them where a colour is expected. Palettes belong to the **project** — which already owns the `Settings` the user's pick is stored in — and are registered from `Screens/styles.py`:

```python
from VIStk.Structures._Project import Project

Project.registerPalette("bmi Light", {
    "page":   wColors.Lowlight.Button,
    "card":   wColors.White,
    "ink":    wColors.Black,
    "muted":  wColors.Grey.Light,
    "bar_bg": wColors.Lowlight.Button.Highlight,   # the chrome, same mapping
})
Project.offerPalettes(["bmi Light", "bmi Dark"], default="bmi Light")
```

- **Nothing is privileged.** The tab bar reads `bar_bg` / `tab_active` / `tab_fg` out of the same mapping as everything else — it is just a widget that gets recoloured. `Styles.CHROME_NAMES` lists what the chrome looks up; an app's own names sit beside them.
- **Fallback, so palettes stay short.** Every palette has a *base* (`"light"` unless told otherwise) and a name it doesn't define resolves through it. Name the handful of colours you care about; the rest keep working.
- **Naming `bar_bg` shades the strip's own states** (`focused` / `unfocused` / `empty` / `empty_hover`) from it, so an emptied or unfocused pane keeps the app's colour — the bug this release opened with, now a property of the mapping rather than a special case. A `"$name"` value copies another colour of the result.
- **API** — `Project.registerPalette` / `getPalette` (case-insensitive) / `paletteNames` / `offerPalettes` / `offeredPalettes` / `setDefaultPalette` / `defaultPalette` / `setActivePalette` / `activePalette` / `setSystemPalettes`, all classmethods so `styles.py` needs no `Project()` (which re-parses `project.json`). `TabBar` keeps `setDefaultPalette` / `setActivePalette` / `activePalette` as the repaint mechanism they delegate to.
- `appearance.color_scheme` now holds a palette name; its default changes from `"system"` to `None`, matching `appearance.tab_style` — *unset* means "the app's default palette".

**Precedence — the user's pick wins.** `Project.setDefaultPalette` declares the app's look; a stored `appearance.color_scheme` override replaces it, and clearing the pick returns to the default. Only a genuine override counts as a pick (`ProjectSettings` drops values equal to their default), so an untouched install wears the app's colours, and a name the app has since renamed falls back the same way. `offerPalettes(default=…)` also *paints* the default, so a screen run without the Host still wears it.

- `TabBar.setPalette(bar=…, tab=…, …)` keeps working as shorthand, now building the app's default palette. **Behaviour change** — these used to be permanent overrides no user pick could displace.

**`"system"` follows the OS.** `VIStk.Styles._system` reads the real preference — Windows `AppsUseLightTheme`, macOS `AppleInterfaceStyle`, Linux `gsettings color-scheme` with a GTK-theme-name fallback — and polls it (4 s) on the Host's root so a theme change mid-session repaints live. Only armed while the active pick *is* `"system"`. `setSystemPalettes(light, dark)` points it at the app's own pair. Every path falls back to light rather than raising.

**Settings → Appearance** replaces the fixed `system`/`light`/`dark` dropdown with the app's offered palettes plus `system` and a blank "app default" entry, applying live on selection.

**Settings-file migration.** `settings.json` gains a framework-written `settings.version` stamp and a `_migrate` step. **v0 → v1:** 0.6.0–0.6.4 wrote `appearance.color_scheme: "system"` into every generated file while the setting did nothing; under the new meaning that stale value would silently pull an app off its own palette and onto the OS theme. An unstamped file has that one value dropped, and the load marks the store dirty so the shutdown flush stamps v1 — after which a deliberate `"system"` pick sticks.

#### Widgets name their colours

Any widget may name a palette colour where a colour is expected, and the name is resolved as the widget is built:

```python
v_label = Label(f_cc, text="Part", bg="page", fg="muted")
```

`VIStk/Styles/_theme.py` wraps `tkinter.BaseWidget.__init__` — the single seam every classic Tk widget passes through, carrying its real Tk class name and the caller's own options — and swaps names for colours **before** Tk creates the widget. The widget is built once, with real colours, exactly as if they had been written literally; nothing is configured afterwards.

The rule is just what the value is:

| Value where a colour is expected | Treatment |
|----------------------------------|-----------|
| `#rrggbb`, or a non-string (a `wColor`) | a colour — passed through, never tracked, never repainted |
| any other string | a name — resolved through the palette |
| a name the palette doesn't define | left for Tk, which accepts its own colour names (`"red"`) and rejects the rest normally |
| an option that doesn't take a colour | never looked at — `text="page"` stays the word "page" |

What each option was named is kept on the widget as `_vcolors` (`label._vcolors.bg == "page"`, `.as_dict()` for all of them). That is the entire switching mechanism: changing palette re-resolves those names. No comparing against old values, no deciding what belongs to whom, nothing per frame — and a widget that never named a colour is never touched. `Project.excludeFromTheme(widget)` stops one widget following along.

The option dicts are copied only when something actually changes, so the common case allocates nothing, and `ttk` widgets (which take no `bg`/`fg`) arrive as `"ttk::frame"` and are skipped.

**ttk styling, with a developer-selectable base theme.** ttk widgets follow the palette through `ttk.Style` instead, and how much lands depends on the theme — so `Project.setWidgetTheme(name)` / `appearance.ttk_theme` picks it, defaulting to the platform's own:

- **`vista`/`xpnative` (Windows default)** — `ttk.Frame` and `ttk.Label` follow the palette, so layout surfaces stay on-theme, but `Button`, `Entry`, `Combobox`, `Notebook` tabs, `Treeview` and `Scrollbar` are drawn by the Windows theme engine and ignore colour options. That is below Tk; interception cannot reach it.
- **`clam`/`alt`/`default`** — Tk-drawn throughout, so every ttk control takes the palette, at the cost of the native look.

`Project.widgetThemes()` lists what the Tk build offers. The shipped `light` palette carries the Windows/Tk defaults (`SystemButtonFace`, `SystemWindow`, black text, the shell selection blue) under its general-UI names, so a widget naming `surface` or `field` looks like an unstyled Tk widget.

#### `vCheckbutton`

**`vCheckbutton`** — `VIStk/Widgets/_vCheckbutton.py`

`class vCheckbutton(vWidget, Checkbutton)` — a drop-in `tk.Checkbutton` (every native option and method works: `variable`, `command`, `select`/`deselect`/`toggle`, `invoke`, `indicatoron`, …) that inherits `background`, `foreground` and `font` from its parent like `vLabel`, and follows a later parent recolour or palette switch. There is no `radius`: the widget paints no fill of its own to round, and the indicator box is Tk's.

Inheriting `bg` alone does not get the scheme grey off a coloured surface, because a Checkbutton has **three** other colours that default to it:

| option | when Tk paints it | what it does instead |
| --- | --- | --- |
| `activebackground` | the whole time the pointer is inside | follows the resting `background` |
| `activeforeground` | likewise | follows the resting `foreground` |
| `highlightbackground` | always — `highlightthickness` is `1` on a Checkbutton, unlike a Label's `0` | follows the resting `background` |

So an inherited-`bg` checkbutton still flashed grey on hover and wore a permanent grey hairline at rest. `_sync_mirrored_colors()` points all three at the resting colours, and re-runs on every change to those — a direct `configure(bg=…)`, the re-inherit after a parent recolour, and the palette switch that goes through that same `configure`. Passing any of the three explicitly keeps it, the same "explicit wins" rule as the inherited props.

`selectcolor` is deliberately left at the system field colour: it is what makes the box read as a box on any surface. On a dark panel with a light `fg`, Tk draws its check glyph in the foreground colour and it can vanish into that light box — native behaviour, identical to a hand-coloured `tk.Checkbutton`; name a `selectcolor` to get the check back.

Covered by `run_vcheckbutton` in `tests/test_vwidgets.py`.

#### Fixes

**Rounded `vButton`s were clickable outside their rounded outline** — a rounded v-widget is still a rectangular Tk window; only the *painting* is rounded. So the cut-off corners stayed fully live: the hand cursor came up, and a click landed, out in the blank triangle beyond the arc where the button visibly isn't. On a full-percent pill — where the radius is half the height — that dead zone is a substantial slice of each end.

- `vButton._v_point_inside(x, y)` tests a widget-relative point against the painted outline, checking each rounded corner against its arc centre. A corner squared by `corners=` stays live, and `radius=0` is inside everywhere.
- `<Motion>` drives the cursor from that test, so the hand appears only over the real shape — bound on the corner tiles too, since in tile mode those *are* what the pointer is over out there. Their static `cursor="hand2"` is gone.
- `<Button-1>` returns `"break"` outside the outline, which stops the `Button` class binding: `tk::ButtonDown` never records the press, so `tk::ButtonUp` never invokes. Tile clicks (`_on_overlay_click`) are gated the same way.
- The `active_fill` hover follows the same rule, since a fill that lights up while the cursor says "not clickable" would just be a second bug. `<Enter>` fires once for the whole rectangle, so `<Motion>` both lights the fill on entering the arc and drops it on leaving — entering *through* a corner no longer misses it.
- Calling `_on_enter()` / `_on_overlay_click()` with no event still hovers/invokes unconditionally: with no event there is no pointer position to honour, and the physical cursor is irrelevant to a programmatic call.

**Rounded `vButton`s in tile mode still lost their corners — permanently** — this is the other half of the 0.6.3 fix. That release neutralised Tk's *active colours*, which is the whole story in **fill mode** (verified: hovering or pressing now produces a 0-pixel change). It is **not** the story in **tile mode** — any rounded button with a caller `image=`, which includes every icon'd tab pill — so 0.6.3's claim to have fixed "rounded `vButton` losing its shape" was true only for fill mode.

The real tile-mode mechanism is not colour at all: once Tk enters `-state active`, it **stops painting the button's overlay children**, and never resumes. The button goes square and *stays* square after the state returns to normal; `lift()` does not recover it. Nothing about the widget reveals the problem — Tk still reports every tile and strip mapped, at the correct geometry, holding the correct image — which is why a colour-based fix sailed straight past it.

Tk sets that state from Tcl (`tk::ButtonDown` on press everywhere; `tk::ButtonEnter` on plain hover under X11/Aqua), so there is no Python call to intercept.

- `vButton._v_refresh_overlays()` re-asserts each overlay's **existing** `PhotoImage`, which is what makes Tk draw it again. Bound to the events bracketing the state change (`<Button-1>`, `<ButtonRelease-1>`, `<Enter>`, `<Leave>`) via `after_idle`, so Tk's class binding has already run. Re-setting the image costs ~0.4 ms and regenerates no artwork — a full `_render_rounded()` restores the same pixels for ~13x the cost.
- The same pass leaves `-state active` and restores `-relief flat`. While Tk is *in* the active state the overlays refuse to paint at all, so a held press would stay square until release; and `tk::ButtonDown` forces `-relief sunken` over the `overrelief="flat"` the widget declares, nudging the label a pixel on every press. Neither costs anything to undo — the active colours are already mirrored, and `tk::ButtonUp` keys its invoke off `Priv(buttonWindow)`, not off `-state`, so clicks still fire.
- Fill mode installs none of this: its rounded artwork is the button's own image, which Tk redraws in every state.

Measured on the reported case (tile mode, no `active_fill`): hover, press, release and a stuck-active state now all render pixel-identically to rest.

**Disabled rounded `vButton`s were stippled** — disabling a rounded `vButton` dithered it with a 50% checkerboard: the fill washed out, the label went mottled, and a tile-mode icon became an unreadable checkerboard of its own colour against the fill.

Tk stipples **any** disabled button that carries an `image`, whatever `disabledforeground` says — its test is `disabledFg == NULL || image != NULL` — and a rounded `vButton` always carries one: the rounded fill occupies the image slot in fill mode, the caller's icon in tile mode. `Button` exposes no `-stipple` option, so passing `disabledforeground` (as PYWOM's BOM bar does) could not suppress it.

Rounded mode therefore owns `state` and `command` outright and never hands Tk `state="disabled"`, reproducing what that state bought instead:

| what `-state disabled` did | what replaces it |
| --- | --- |
| greyed the text *and stippled* | `foreground` ← `disabledforeground` (`SystemDisabledText` by default) |
| gated `$w invoke` | `vButton._v_dispatch`, installed as the real `-command`, returns early |
| dropped out of tab traversal | `takefocus=0` (`tk::FocusOK` → 0, same as before) |

- The gate has to live in `-command`, not in an `invoke()` override: `tk::ButtonUp` calls the **Tcl** widget command, so a Python override never sees a real mouse click. Owning the `-command` slot also means a callback assigned *while* disabled is kept and fires on re-enable, with no save/restore to fall out of sync.
- `cget("state")` / `cget("command")` (and `w["state"]`, which `Misc` binds to its own `cget`) report what the caller set, not the faked-normal native state.
- `state=` is now intercepted in `__init__` as well as `configure`. It previously reached `Button.__init__` → Tcl unseen, so **a button constructed already disabled silently ignored `disabled_fill`** and rendered as if enabled — fixed by the same change.
- Disabled colours are applied through `vWidget.configure`, bypassing `vButton.configure`'s resting-colour tracking; recording `disabled_fill` as the resting colour would have made re-enabling restore the greyed one.
- `radius=0` is untouched — `state` and `command` pass straight to Tk, gating and all.

**Tab bar lost its colour when a pane emptied** — a bar recoloured with `TabBar.setPalette(bar=…)` (or by a `TabStyle` whose `palette` overrides `bar_bg`) reverted to the scheme grey as soon as its last tab closed. The strip never paints `bar_bg` directly: it paints one of four *state* roles — `focused`, `unfocused`, `empty`, `empty_hover` — and `setPalette` only carried `bar_bg` and `focused` across, leaving `_update_empty_state()` to paint the stock `grey55` / `grey22`. The same stale-companion bug dimmed an unfocused pane to `grey52` on top of an app-coloured bar.

- `Styles.bar_companions(bar, skip=…)` derives all four states from the bar colour, using `dim()` / `lift()` shading that reproduces the relationships the shipped schemes already used. Both flip direction at the extremes, so a near-white bar still gets a visible drag highlight and a near-black one still gets a visible empty state.
- `dim` / `lift` parse hex and `greyNN` without a Tk root — `Screens/styles.py` runs before the first window opens — and fall back to `winfo_rgb` for other Tk colour names, or leave the colour untouched when it can't be resolved.
- Applied from both `TabBar.setPalette()` (where the derived values are sticky like the rest) and `Styles.resolve()` (only when a style actually overrides `bar_bg`). Naming any of the four states explicitly still wins, and `classic` on either scheme resolves byte-identically to before.
- `tests/test_tab_palette.py` covers the shading helpers, the derivation, and both entry points (no display required).

**Right-aligned menubar entries jumped to the left on every tab switch** — a native patch (`MFT_RIGHTJUSTIFY`, or a bitmap) survives only until Tk's next menu mutation, so `HostMenu` re-applies it on `after_idle`. But **Tk defers its own native menu rebuild to an idle callback too**, and whichever is queued first runs first — so the re-patch only lands correctly when the burst's first scheduling call also mutated Tk.

A tab switch opens with `restore_defaults()`, and for a screen that only *replaces* shared cascades (`set_screen_items(…, label="Edit")` — an in-place `entryconfigure`, adding no menubar entry) there is nothing to delete, so it mutates nothing and merely schedules. That queued the re-patch **ahead** of Tk's rebuild: it re-applied a patch that was still intact, cleared the pending flag, and then Tk rebuilt and wiped it — with every later call in the burst suppressed by that same flag, nothing was left queued to put it back. PYWOM's Help button therefore sat at the left edge, and the user badge lost its bitmap, until an unrelated caller happened to invoke `refresh_native()` — in PYWOM, the badge's own 1-second self-heal tick, so the entry visibly snapped back up to a second later.

- `_schedule_native_refresh()` now **cancels and re-queues** the outstanding callback instead of suppressing new requests while one is pending. A burst still costs a single re-patch — but one guaranteed to run after the last mutation in it, and so after Tk's rebuild. `_native_refresh_pending` (a bool) becomes `_native_refresh_id` (the `after_idle` id).
- Screens that add a top-level cascade of their own (PYWOM's `"Navigate"`) were never affected: the deletion in `restore_defaults()` put Tk's rebuild first by luck. That asymmetry is gone.

---

Nuitka's `--module` output holds the Python and nothing else, so a shared package compiled to a single `.pyd` lost every non-`.py` file that lived beside it. 0.6.3 fixed this for `collect_packages` by dir-shipping them whole, but that is not an option for a package that must ship as compiled machine code rather than bytecode.

`_compile_one_shared()` now mirrors each compiled package's data files into `runtime/<pkg>/` after the build.

- **`runtime/<pkg>/`, not `runtime/`** — a compiled package reports a *synthesized* `__file__` of `<dir-of-pyd>/<pkg>/__init__.py`, as though it were still a real package directory beside the `.pyd`. `Path(__file__).parent` therefore resolves into that folder, and data written there is found exactly where the source package would have put it.
- The sibling directory does **not** shadow the `.pyd`: a folder with no `__init__` is only a namespace portion, which loses to an extension module, and compiled submodules keep resolving from inside the `.pyd`.
- Python sources are skipped — they are already compiled in — so this ships the same payload `collect_packages` would deliver, minus the code. Nothing is created for a package with no data files, and each package writes only under its own destination, so the parallel shared-package phase stays threadsafe.

The motivating case is pywomlib, whose `__init__` runs `json.loads((Path(__file__).parent / "paths.json").read_text())` at **import** time — a release missing that file could not import the library at all, and the failure surfaced as a broken app rather than a failed build. It ships 48 data files (`paths.json`, `.dll`s, fonts, images) totalling ~8.8 MB.

---

A cascade's contents were fixed the moment the menu was built: `HostMenu._populate()` walked the item specs once, and a nested `{"label": ..., "items": [...]}` was expanded there and then. Any menu whose entries are *data* rather than *structure* — a recent-files list, recently used machines, a jump list — was stuck with whatever it held at Host startup. The per-screen override mechanism was no help: it patches leaf `command`/`state` only, never submenus, and only on tab activate.

A cascade's `items` may now be a **zero-arg callable** returning the usual item-spec list:

```python
{"label": "New",         "items": [{"label": "Work Order", "command": new_wo}]}   # static, unchanged
{"label": "Open Recent", "items": recents.items}                                  # rebuilt on every open
```

The submenu is wired to Tk's own `postcommand`, so the OS menu widget does the work — no custom widget, no polling, no restart. Every time the user opens it, the menu is cleared and repopulated from the callable.

- **Works at every layer** — `set_project_items`, `set_screen_items` and `build_shared_menu` all route through `_populate`, so a dynamic cascade can come from the project layer, a screen's `configure_menu`, or the shared menu. `build_shared_menu` additionally accepts a callable as a whole top-level cascade (`{"Recent": recents.items}`); such a cascade tracks no override defaults, since it has no build-time leaves to restore.
- **Seeded at build time as well as on post.** The Windows menu manager never posts a menu with no entries, so a submenu that started empty would never get the chance to fill itself — the callable therefore runs once when the cascade is created, too.
- **An empty result renders a disabled placeholder**, `(empty)` by default or an `empty_label` given alongside `items`, rather than an empty floating panel.
- **A raising callable leaves the last good entries in place** — the factory runs before anything is deleted, and the traceback still goes to stderr.
- **Purely additive.** A list-valued `items` behaves exactly as before, and dynamic cascades survive `clear_screen_items()` / `restore_defaults()` the same way static ones do — the stored spec holds the callable, not an expanded list.

The callable runs on the UI thread while the menu is posting, so it must stay cheap: in-memory state or a small local file, never the network.

`tests/test_hostmenu_dynamic.py` covers all of it, including the real native Windows menubar path (`WM_INITMENUPOPUP`) driven with actual keystrokes.

Closes #193; unblocks PYWOM #106 (File ▸ Open Recent).

**`Tooltip` — placement, persistence and theme colours**

Driven by PYWOM's event log, where a tooltip hangs off every cell of a dense
18px-row grid — the placement and dismissal behaviour that passed unnoticed on
sparse Help buttons became obvious there.

- **`anchor` names which corner of the tip lands on the pointer** — `"nw"`,
  `"ne"`, `"sw"`, `"se"`. The new default `"sw"` puts the **bottom-left corner
  on the cursor**, so the tip rises above the pointer with its left edge lined
  up. `"nw"` is the previous below-right placement. Anchoring needs the tip's
  measured size, so positioning moved to after the label is built; the popup is
  created withdrawn and deiconified once placed, so it never flashes at the
  wrong spot first.
- **`offset` is now a nudge applied after anchoring**, defaulting to `(0, 1)` —
  one pixel down, so the bottom border clears the cursor hotspot instead of
  sharing that pixel row with it. It replaces the old hardcoded `+12/+16`,
  which no caller could tune.
- **The tip no longer vanishes when you point at it.** Leaving the widget starts
  a grace period (`grace_ms`, default 250) instead of destroying the popup, and
  the tip's own `<Enter>` cancels it; while the pointer is on the tip it stays
  up indefinitely, and leaving it restarts the grace period. This is what makes
  a `"sw"`-anchored tip usable at all — it sits directly above the cursor, so
  moving onto it fires `<Leave>` on the widget first, and the old code destroyed
  the tip the instant you tried to reach it. Re-entering the widget while a tip
  is up cancels the pending hide and does not schedule a second show, so
  crossing back and forth never rebuilds the popup.
- **Clamped to the desktop.** The position was previously applied raw, so a tip
  near the right or bottom edge ran off-screen — worst on the widest content,
  which is what most needs a tooltip. It now flips to the pointer's other side
  rather than sliding along the edge, so the cursor never ends up on top of the
  text.

  Bounds come from the **virtual root** (`winfo_vrootx/y` + `winfo_vrootwidth/
  height`), not `winfo_screenwidth/height`. On a multi-monitor setup the latter
  report the *primary monitor only* — measured on a two-monitor machine, screen
  is 2560×1440 while vroot is 5760×1440 — so clamping to them would drag a tip
  shown on a secondary display back onto the primary one, a worse bug than the
  overflow being fixed. A tip can still straddle the seam between monitors and
  does not account for the taskbar; both are cosmetic, and fixing them needs the
  work area of the monitor under the cursor (`MonitorFromPoint` +
  `GetMonitorInfo`), which brings a DPI-virtualisation mismatch with Tk's
  coordinate space.
- **Colours follow the theme.** `background` / `foreground` now default to
  `None`, meaning the active palette's `surface` / `text` roles — a light grey
  (`#f0f0f0`) on the light scheme, dark (`#2b2b2b`) on the dark one — instead of
  the fixed `#FFFFE0` tooltip yellow. Resolved per show rather than cached at
  construction, so a tip built before a theme switch paints in the current
  theme. Plain `tk` widgets do not resolve role names themselves (only vWidgets
  and ttk styles do), so the lookup goes through `Styles._theme.current()`
  directly, falling back to literals when no theme is installed. Passing an
  explicit colour still overrides.

All five are defaults, so every existing tooltip changes appearance and
behaviour without touching its call site — that is intended, not incidental.

Closes #194.

#### `ScrollableFrame` keeps the wheel while the pointer is over its content

Hovering a `ScrollableFrame`'s *contents* and turning the wheel did nothing.
Scrolling only worked over a bare patch of canvas — a margin, a gap between
widgets, the strip beside the scrollbar — which made it read as intermittent,
because most screens leave some canvas showing. Any frame whose content tiles
the viewport never scrolled at all.

The wheel is routed through one class-level "who is under the pointer" pointer,
armed on the canvas's `<Enter>` and cleared on its `<Leave>`. But Tk delivers a
`<Leave>` to a widget when the pointer merely crosses into one of its
*descendants*, and the content frame is a child of the canvas — so the pointer
touching any content cleared the owner, and the wheel had no target for exactly
as long as the user wanted to scroll.

Tk distinguishes the two crossings with a detail field (`NotifyInferior`), but
tkinter's `Event` never carries it: `%d` is absent from `_subst_format`, so
`event.detail` does not exist on any platform — not a portability risk to test
around, simply unavailable. The frame instead asks what is *actually* under the
pointer on `<Leave>` and walks up from there, releasing the wheel only when
nothing on that chain is itself.

Ownership is still cleared on a genuine exit, so one frame going sticky cannot
starve the others. Nested scroll frames hand the wheel to the innermost one
under the pointer: `<Enter>` re-arms at every level, and because only the
current owner may release, the result does not depend on the order Tk delivers
a crossing's `<Leave>`/`<Enter>` pair in. The content frame now claims ownership
on `<Enter>` too, re-arming if a stray `<Leave>` ever does get through.

The smooth-scroll animation (`_tick_scroll`, `yscrollincrement=1`) is untouched
— the bug was entirely in the Enter/Leave bookkeeping above it.

#### The global wheel binding survives a third party's `unbind_all`

A second, worse way to lose the wheel, and the one that bites hardest in a
tabbed app. `bind_all` / `unbind_all` is a common Tk idiom for "scroll this
canvas while the pointer is over it":

```python
canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_wheel))
canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
```

`unbind_all` takes **every** handler for the sequence with it — including
`ScrollableFrame`'s. The loss is app-wide and permanent: `_bound` stays `True`,
so no later construction re-binds, and not even a brand-new `ScrollableFrame`
brings the wheel back. One such canvas anywhere in the process (PYWOM has three
— PNEditor's design canvas, ProcessFlowEditor's library and step canvases) kills
the wheel on every scroll frame in every tab for the rest of the session, which
is what made the failure look sporadic and unrelated to the frame being used.

`_on_enter` now re-asserts the binding instead of trusting the one made at
construction, so the wheel comes back as soon as the pointer next enters a
scroll frame. It is a single Tk call on an infrequent event, and `bind_all`
without `add` replaces rather than accumulates, so exactly one binding stays
installed. Apps using the idiom above keep working: each side re-claims on its
own `<Enter>`.

Fixing it here rather than at the call sites means no app has to know the idiom
is hazardous.

**v-widgets follow their parent's background live**

Inherited props were read off the parent once, at construction, so recolouring a
parent left every v-child on the old colour until something called `refresh()` by
hand. A screen that recolours a panel — or a palette switch reaching a container
whose children named no colour of their own — visibly came apart.

Tk offers nothing to bind to here. `<Configure>` is a *geometry* event (size,
position, border width, stacking); a colour-only change fires no event at all, and
there is no such thing as an option-changed event. The only place the change is
observable is the call that makes it, so `Misc.configure` — the single seam every
widget's `configure` / `config` / `widget[opt] = value` bottoms out in — is wrapped
to notify the children after the colour lands. Armed by the first v-widget built,
alongside the palette's existing `BaseWidget.__init__` seam.

- **The parent needn't be a v-widget.** The child does the inheriting, so a plain
  `Frame`, a `LayoutFrame`, a `Label` used as a container all propagate. Wrapping
  the v-widgets instead would have covered only v-parents, which is the case that
  needed it least.
- **Cascades to any depth with no recursion.** `refresh()` reconfigures the child's
  own background, which re-enters the same seam for the grandchildren.
- **Explicit options are still untouchable**, exactly as at construction — and an
  explicit `bg` therefore stops the cascade for its own subtree.
- **Rounded children re-blend.** `corner_bg` defaults to the parent's background, so
  a rounded child follows a recolour even when its own fill is explicit; one given a
  `corner_bg` outright keeps it.
- **Nothing is registered or tracked** — no registry, no weakrefs, no bindings to
  install or clean up. The notify runs only when a background option was part of the
  call, then walks `winfo_children()` skipping anything without `_on_parent_bg`.
- `refresh()` now skips writing a prop whose value is unchanged, so a no-op recolour
  doesn't walk the subtree.

`RoundedContainer` also syncs its lowered background label on every render: the image
that normally hides that label can't be built before the frame has a real size, so a
recolour while the frame is still unmapped — what a parent-background change during
screen build looks like — used to leave the old fill showing until first `<Map>`.

`tests/test_vwidget_inherit.py` covers plain/`LayoutFrame`/v parents, all three
spellings of the call, depth-3 cascade, explicit-bg stops, rounded corner blend, and
a palette switch.

---

### 0.6.6 AutocompleteEntry `preselect`

`AutocompleteEntry` takes `preselect=` (default `True`, today's behaviour). With
`preselect=False` the popup opens with nothing highlighted, so `Return` is the
entry's own until the user arrows into the list: it closes the popup and reaches
the entry's other `<Return>` handlers instead of accepting the first suggestion.
`Down` / `Up` highlight as before, and `Return` then accepts; `Tab` still takes
the first match.

For an entry whose suggestions appear on almost every keystroke - PYWOM's
LibrarySearch completes words as they are typed - where a pre-selected first
match turned every `Return` meant to run the search into "accept a completion".

---

### 0.6.6 AutocompleteEntry for lists: `separators`, `insert`, `match="source"`

For a field that holds several items -- a To line of email addresses:

- `separators=", ;"`: only the item after the last separator is completed;
  accepting replaces just that item and adds the first separator and a space,
  ready for the next. An empty item shows no suggestions.
- `insert=`: a callable turning the chosen suggestion into the text that goes
  in, so a suggestion can show more than is inserted ("Dana - Acme #112
  <dana@acme.com>" puts in "Dana <dana@acme.com>").
- `match="source"`: a callable's suggestions are kept as it gives them, for a
  lookup that matches on more than the suggestion's words (a rolodex number).

All three default to today's behaviour. For PYWOM's WOM Mail, which offers the
rolodex's addresses in To, Cc and Bcc.

---

### 0.6.6 PasswordEntry

`PasswordEntry`: a `ttk.Entry` for a password with an eye at its right edge.
Hovering the eye shows what has been typed while the pointer is there;
clicking it keeps it shown until clicked again (`revealed`, `set_revealed()`).
Otherwise an ordinary entry -- `textvariable`, `font`, `bind`, `state` -- so it
drops in wherever a password entry already is; the eye hides while the entry
is disabled. The eye is drawn, not loaded, so the widget ships no image files.

For PYWOM's sign-in window, which had its own eye built in, and WOM Mail's
account form, which needs two.

---

### 0.6.6 `center_on` sizes a window that hasn't been shown yet

`WindowGeometry.center_on` read the window's size with `winfo_width` /
`winfo_height`, which report 1x1 until a window has been shown at least once.
A popup built and centred before its first appearance could open as a 120x1
sliver (PYWOM's New Dash Number window did). It now falls back to the size the
window's contents ask for (`winfo_reqwidth` / `winfo_reqheight`) when the
reported size is 1 or less; a window that knows its size is unchanged.

---

### 0.6.7 Right-click Cut, Copy, Paste and Select All

Right-clicking any text box -- entry, combobox, spinbox or multi-line text -- in
any window opens Cut, Copy, Paste and Select All, with the ones that would do
nothing greyed. `Root` and the Host install it once at start-up
(`VIStk.Widgets._EditMenu.install_edit_menu`), so screens need no change.

- A widget that binds `<Button-3>` itself keeps its own menu.
- A masked password can be pasted into, but not cut or copied.
- Cut and Paste are followed by a `<KeyRelease>`, so a screen that checks a box
  after each key sees them too.

### 0.6.8 Menus open at once

- `Project()` reads `project.json` twice, not twice for every screen in it, and
  `VISMenu` loads the project once, not once for every item. With the project on
  a network drive, a menu of eleven items took over two seconds to open.
- `MenuItem` takes `project=`, a `Project` already loaded.

---

### 0.6.9 Split windows: every pane's tabs run, and keep their names

- Fixed: after a window was split, the tabs in the new panes no longer had their
  `loop()` called, so a screen that updates itself froze there. The tab limit
  didn't count them either
- Fixed: a tab dragged to the left or the top of a pane landed below it.
  `SplitView.split` takes `"left"` and `"up"` as well, and returns the pane that
  keeps the tabs and the new one
- Fixed: a split pane went to its last tab. It stays on the one that was showing
- `Host.open(screen, args, beside=widget, split="right")` opens a tab in the pane of
  the tab the widget is in, or in a new pane on one side of it
- Fixed: splitting a window, or closing one of its panes, put the screen's name in
  front of a tab that names itself ("WO 21930" became "WorderEditor — WO 21930"),
  and closing a pane also stopped the names of the tabs left from changing

### 0.6.10 Settings: a panel can keep its own values

- `ui.on_save(fn)`: a registered panel can have something run when Save is pressed,
  for values it keeps somewhere other than `Project.Settings`
- `Host._open_settings(panel)` opens Settings on that panel's tab

## Planned

### 0.5.2 Screen Isolation (per-tab namespaces, wrapper `.pyd`s, always-Host)

Implemented in **PR #141** (merged to `master`, pending PyPI release). Isolates each open tab's Python state and collapses the per-screen build to a single wrapper `.pyd`.

**Per-tab namespaces**

- Each open tab gets an isolated namespace registered as `Screens.<name>__tab<id>` / `modules.<name>__tab<id>`, built by `TabManager._build_namespace` via a routing `__import__` that redirects absolute imports to the per-tab variants.
- A `_PerTabProxy` stands in for the top-level `Screens` / `modules` bindings, so attribute access (`Screens.<X>.f_wonum.build`) walks into the per-tab namespace instead of the shared package.
- Fixes the bug where two tabs of the same screen shared module-level state (`StringVar`s, global widget refs, loaded data).

**Wrapper `.pyd` build**

- The release pipeline collapses each screen's three former artifacts (entry `.pyd` + `Screens/<name>.pyd` + `modules/<name>.pyd`) into a single wrapper `runtime/<stem>.pyd` holding marshalled bytecode for the entry script and every `f_` / `j_` / `m_` in an `_EMBEDDED` dict.
- `TabManager` reads code from `_EMBEDDED` in release mode and from source files in dev mode (discriminated by `scr.script_path`).
- `_compile_one_screen_package` / `_compile_one_module` and the `--include-package` / `--nofollow-import-to` dance they required are removed; `runtime/` is auto-wiped at the start of every full release.

**Always-Host model**

- Standalone per-screen `.exe`s are dropped — every screen opens through the Host as a tab or chromeless `DetachedWindow`; one `.exe` ships per project (the Host).
- The `release` field on `Screen` gates Start Menu shortcut creation (installer change).

> Note: an earlier "Screen Isolation" plan (a cross-screen import linter `_Lint.py`, a `shared/` package convention, per-screen `--include-package`) was **superseded** by the per-tab-namespace + wrapper-`.pyd` design above and is **not** part of #141 — the linter / `shared/` convention remain possible future work.

---

### 0.5.3 Single-Instance Host, CLI Commands & Cross-Platform Packaging

Built on PR #143 (`host-single-instance`) — implemented and verified, not yet released. One Host per project/user, a non-GUI **CLI command** path invoked as a bare subcommand (`<project> <command>`), and the cross-platform packaging to ship it.

**Single-instance Host**

- Binding a per-project/user `127.0.0.1` port is the mutex: the first launch is the primary Host; a later `<project>.exe <Screen>` forwards its open request to the running Host (which raises the window) and exits — no second process.
- **dev/compiled lock domains (#151):** the port keys on `title + user + mode`, where mode is `dev` vs `compiled` (via `is_compiled()`, below). A `python .VIS/Host.py` dev Host and a compiled `<title>.exe` are separate single-instance domains and run side by side; each CLI client routes to its own.
- **Compiled-mode detection (`is_compiled()`):** one helper in `_VINFO` answers the question every dev/compiled call site actually asks — *is `sys.executable` the bundled app binary, or a python interpreter?* — keyed on the executable basename (`python*` ⇒ dev). It replaces `sys.frozen` at the sites that misfired under Nuitka `--standalone` (which, unlike PyInstaller / Nuitka-onefile, does **not** set `sys.frozen`): `getPath()` — so a CLI command typed in an arbitrary directory still finds `.VIS/` instead of the Host entry script dying on `import modules.*` before it can route — plus `Host._register_startup` (run-at-login command) and `Screen.load` (no-spawn guard). `_compute_lock_port` and the `host.txt` template route through it too, so there's a single source of truth.

**Host CLI commands**

- Invoke as a **bare subcommand**: `<project> <command>` (e.g. `WOM ping`) — no mode flag. A registered screen name still launches the GUI (the screen registry is checked first); any other first word is a command, and an unknown one prints a usage error listing `commands.__all__`.
- A command is a project file **`commands/c_<name>.py`** with an entry **`_c_<name>(args)`** (mirrors the `_m_<name>` convention). `_c_<name>` runs **on the running Host** and returns a `(callable, args)` continuation for the terminal side, or `None`; `args` is the words after the command name.
- Discovery via **`commands.__all__`** — built dynamically in dev (`commands/__init__.py` scans `c_*.py`), baked **static** into `commands.pyd` by `VIS release`. The Host imports `commands.c_<name>` lazily.
- VIStk ships **no** commands. `VIStk.Objects._cli` is just the transport — a continuation prints terminal-side by ending with the builtin `print` (it crosses as `builtins:print`); no VIStk wrapper needed.
- **No Host running:** a CLI command still runs — in-process and **headless** (no Tk, no socket; `Host._cli_run_local`), and never launches the GUI as a side effect of being the first instance. The continuation chain executes locally with `_HOST_INSTANCE` left `None`, so commands that read live Host state degrade gracefully (e.g. `ping` reports `open_windows=0`). An unknown command still prints the usage error.

**CLI help, aliases & screen intercepts**

- **`--help` / `-h`:** `<project> --help` lists every screen and command as `name | alias…` + short help; `<project> <cmd> --help` prints the long help. A `c_*.py` documents itself with **`__help__`** (a list of strings: `[0]` short, `[-1]` long; one string ⇒ short == long). Answered terminal-side before any Host/lock — no running Host needed. Screens with no `c_<Screen>.py` get auto help `Launches the <Screen> screen.`; missing command help degrades to `(no description)`.
- **Aliases (`__alias__`):** a str or list on a `c_*.py` gives a command **or** a screen alternate names — `__alias__ = "pong"` in `c_ping.py` makes `WOM ping` == `WOM pong`; `__alias__ = "ewo"` in `c_WorderEditor.py` makes `WOM ewo` open WorderEditor. Resolution: exact name (screen → command) first, then alias, case-insensitive; real names beat aliases. `_resolve_startup` (replacing `_resolve_startup_screen`/`_args`) routes the first non-flag token through this registry.
- **Screen intercepts (`_c_<Screen>`, Option 2):** a `c_<Screen>.py` may add an `_c_<Screen>(args)` intercept that runs on the Host before the screen opens — return `None` → launch with the original args, a `list` → launch with transformed args, a `(callable, args)` continuation → run terminal-side as a CLI response and do **not** open the screen (e.g. arg validation). Host-running routes through `Host._run_screen_intercept` over the exchange; no-Host runs it in-process, then becomes the GUI Host with the resulting args (or stays headless for a continuation). `_resolve_command(<screen>)` doubles as the intercept lookup.

**CLI transport — continuation-passing two-pump**

- Two roles, same shape: **H** (running Host, Tk loop) and **T** (terminal-launched). Each has a queue, a pump, and a socket bridge.
- Continuations cross the socket **by reference** (`module:qualname`, re-imported on the far side — both ends are the same binary). Closures can't cross; args must be JSON-serializable.
- Every message gets exactly one response; T exits when its queue is empty and no request is outstanding. H-side functions must not block (Tk loop); T-side may block (`input()`).

**Cross-platform packaging**

- **Windows two-binary:** `<title>.exe` (PE subsystem 2 = GUI, no console flash) + `<title>.com` (subsystem 3 = console, shell waits + stdio), produced by copying the exe and patching the PE subsystem byte (`_Release._patch_pe_subsystem`). Typed `<title>` resolves to `.com` first via `PATHEXT`.
- **Linux daemonize (#152):** a GUI launch `fork`+`setsid`s so the terminal is freed and the Host runs detached (daemon stdio → `<tmpdir>/<title>_host.log`); CLI commands stay foreground so their stdio works — the Linux mirror of the console `.com`.
- **`commands.pyd` build:** `nuitka --module --include-package=commands` over a build copy carrying a static `__all__`, run from the build-copy parent so the source and copy `commands` packages don't collide.

**Shared-package fix (#150)**

- `compile_shared()` shipped *all* of `site-packages` when a `hidden_imports` entry was a single-file module (e.g. `six` → `os.path.dirname(six.py)` resolves to site-packages). Single-file modules are now detected and shipped as one sourceless `runtime/<pkg>.pyc`.

---

### 0.5.4 ContextMenu Widget

A reusable right-click popup menu so screens stop hand-coding the `tkinter.Menu` + `tk_popup` boilerplate (the pattern `TabBar` carries today).

**`ContextMenu`**

- Thin wrapper over the *native* `tkinter.Menu` — keyboard navigation, hover submenus, click-outside dismissal and screen-edge clipping all come from Tk for free. Renders as the classic system menu, not a ttk-themed widget.
- Passing a `widget` auto-binds the right-click (`button="<Button-3>"` default); omit it and drive the menu manually via `show(event)` / `popup(x_root, y_root)`.
- `items` may be a list of item-spec dicts **or** a callable `(event) -> list`, re-evaluated on every popup so the menu can reflect what was clicked (e.g. the step under the cursor).
- Item spec reuses the VIStk menu convention shared with `HostMenu`: `{"label", "command"}` leaf, `{"label", "items": [...]}` cascade, `{"separator": True}`. Per-item extras: `"state": "disabled"`, `"accelerator"`, and `"checkbutton"` with `"variable"`.
- `set_items(items)` swaps the source; owned `Menu` objects are rebuilt per popup and destroyed with the bound widget.

> Note: this is the native-menu approach chosen for speed of delivery. A fully VIStk-styled context menu (custom `overrideredirect` Toplevel with themed rows, icons, hover highlights) remains possible future work — see the 1.0.0 tkinter-styles exploration.

---

### 0.7.X Defaults, Navigation, and Updating Tools

- Modify default imports
- Default templates
- Enable/Disable Keyboard Navigation
- More Navigation tools
- Update tools to ensure that updating VIS will not break code
- - Should include warning if a VIS commands run but there are out of date VIS features (Host.py)
- Tools to update created binaries

---

### 0.8.X Advanced Creation and Restoration

- Create VIS project in new folder
- Default `.gitignore` for VIS projects
- Repair broken screens to use templates

---

### 0.9.X Notifications

- `Toast` — non-blocking status overlay that auto-dismisses after a delay; respects the global notification enable/disable setting from 0.6.X

---

### 1.0.0 Full Release

- Explore tkinter styles
  - Setting screen styles
  - Creating global styles
- Sample VIS programs showing Icons, modules, Screens, menus

---

### Anytime

- Show subscreens as subprocess in task manager
- Crash Logs
- Tutorial
- VIS GUI
  - GUI for VIS default settings
  - GUI for VIS project settings (defaults, screens, icons)
- Auto updating of things like icon and script when changes are made
