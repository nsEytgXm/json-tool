# JSON Tool

A terminal app for formatting and comparing JSON. It uses Python 3.10 or later and comes with no third-party Python dependencies.

## Install

```sh
git clone https://github.com/nsEytgXm/json-tool.git
cd json-tool
./install.sh
json-tool
```

The installer puts a standalone executable at `~/.local/bin/json-tool` without requiring sudo. If that directory is missing from your PATH, add it to your shell configuration or run `~/.local/bin/json-tool`.

Run `./install.sh` again to pick up changes to the project. To install elsewhere, set `PREFIX` before running the installer. The command is placed in `$PREFIX/bin`. To remove the default installation, delete `~/.local/bin/json-tool`.

You can also run `./json-tool` directly from the project folder.

## Format and copy

Press **1**, then paste JSON using your terminal’s paste shortcut or press **v** to read the clipboard. The formatted result appears as soon as the paste finishes. Press **c** to copy the full result, including folded and off-screen lines.

## Compare two documents

1. Press **2** and paste the first document into **Left**.
2. Press **Tab** and paste the second document into **Right**.
3. Use **n** and **Shift+n** to jump between changes. The middle column marks additions with `+`, removals with `-`, and changed values with `~`.
4. Press **c** to copy the formatted document from the active pane. **Tab** switches the paste and copy target.

The comparison aligns object keys regardless of order. It keeps array order and aligns matching entries where possible, so a single insertion usually shows as one added row. It preserves number spelling and treats forms like `1` and `1.0` as different.

## Navigate and edit

| Key | Action |
| --- | --- |
| ↑ / ↓, Page Up / Down | Scroll through rows |
| ← / → | Scroll horizontally |
| Home / End | Jump to the first or last row |
| Space | Collapse or expand the selected object or array |
| e | Edit the active document |
| Ctrl+S | Apply an edit |
| Ctrl+U | Clear the editor |
| Esc | Cancel the edit |
| q | Quit from the result view |

Invalid JSON is rejected on paste. The app shows the reason in red and keeps the current document or editor text intact. The app also accepts a JSON object or array wrapped in a JSON string, such as `"{\"enabled\":true}"`.

Clipboard shortcuts use the built-in macOS clipboard commands. On Linux, they use `wl-clipboard` or `xclip` if installed.
