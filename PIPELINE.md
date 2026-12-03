# Live Walls — Image Ingestion & Day/Night Pipeline Reference

This document outlines the end-to-end pipeline for adding new wallpapers, synchronizing `day.txt` / `night.txt`, updating the HTML playlists, and how the browser runtime interleaves newly added images into the active shuffle deck.

---

## 1. Directory & Source-of-Truth Layout

| Location | Role | Git Status |
|---|---|---|
| `~/Desktop/Asia Pictures` | Local master collection of original high-res photos | Outside repo |
| `/Volumes/iMac Files/Asia Pictures` | Shared network mirror of original photos | Outside repo |
| `converted/` | Optimized Retina 5K `.webp` files served by Plash | Gitignored |
| `day.txt` | User-curated source-of-truth list of daytime wallpapers | Tracked |
| `night.txt` | User-curated source-of-truth list of nighttime wallpapers | Tracked |
| `index.html` | Main Plash webpage containing `dayImages` & `nightImages` | Tracked (`--skip-worktree` often enabled) |
| `index.personal.html` | Local personal copy updated alongside `index.html` | Gitignored |

### Where `day.txt` and `night.txt` Come From
- `day.txt` and `night.txt` are maintained externally by the user on another system (categorizing each photo by whether it depicts daytime or nighttime) and copied into the `live-walls/` root whenever new photos are added.
- Entries can be raw original filenames (e.g., `Shimla_night.jpg`, `Landscape_of_Shimla_,_Himachal_Pradesh.jpg`) or already-slugified names. Blank lines, `#` comments, and accidental `day.txt` / `night.txt` self-references are ignored.

---

## 2. Step-by-Step Ingestion Pipeline (`add_walls.sh`)

When new images are added to `~/Desktop/Asia Pictures`:

1. **Identify & Expand Inputs**:
   - `add_walls.sh` accepts file paths, directory paths, or `--sync` (`-s`) to skip conversion and only re-index.
   - Supported extensions: `jpg`, `jpeg`, `png`, `heic`, `heif`, `webp`, `tiff`, `tif`, `avif`, `bmp`.
2. **Filename Sanitization (`sanitize_filename`)**:
   - Strips the original extension.
   - Normalizes Unicode (`NFKD` -> ASCII), lowercases, and replaces non-`[a-zA-Z0-9._-]` runs with `-` (collapsing repeated dashes and trimming leading/trailing dashes).
   - If no Latin alphanumeric characters remain, falls back to cleaned Unicode letters/numbers (`NFC`), or an MD5 hash slug (`wall-<8chars>`) if still empty.
   - Appends `.webp` (e.g., `National_Martyrs'_Memorial_3.jpg` -> `national_martyrs-_memorial_3.webp`).
3. **Deduplication**:
   - Checks if `converted/<slug>.webp` already exists. If so, skips it unless `--force` (`-f`) is passed.
4. **Dimension Clamping & Decoding**:
   - Reads `pixelWidth` and `pixelHeight` with macOS `sips`.
   - Clamps oversized images to `MAX_WIDTH=7680` and `TARGET_HEIGHT=2880` (`cwebp -resize`) to protect WebKit memory.
   - Formats that `cwebp` cannot decode directly (`heic`, `heif`, `tif`, `tiff`, `bmp`) are first decoded to a temporary TIFF via `sips -s format tiff`.
5. **WebP Encoding**:
   - Encodes to `converted/<slug>.webp` using `cwebp -q 88 -m 6 -mt`.
6. **Automatic Sync Trigger**:
   - Calls `python3 sync_day_night.py` at the end of the run.

---

## 3. Playlist Synchronization (`sync_day_night.py` / `sync_day_night.sh`)

`sync_day_night.py` reconciles `converted/*.webp` with `day.txt` and `night.txt`:

1. **Scan Disk**: Collects all non-hidden `.webp` filenames in `converted/`.
2. **Resolve `day.txt` and `night.txt`**:
   - Each valid line is mapped to its `.webp` target using `sanitize_filename(raw)`, direct `<stem>.webp`, and a case-insensitive fallback against `converted/`.
   - Lines that don't match any existing file in `converted/` are ignored (prevents broken image URLs).
3. **Conflict & Unassigned Resolution**:
   - **Night wins on overlap**: `day_set = day_set - night_set`.
   - **Graceful default**: Any `.webp` in `converted/` not listed in either `day.txt` or `night.txt` is automatically added to `dayImages` so newly imported photos are never orphaned.
4. **Update HTML Files**:
   - Sorts `day_set` and `night_set` alphabetically as `converted/<filename>.webp`.
   - Creates `.bak` backups of `index.html` and `index.personal.html`.
   - Replaces the `const dayImages = [...]; const nightImages = [...];` block in both HTML files.
5. **Auto-Reload Plash**:
   - Unless `--no-reload` is passed, checks `pgrep -x Plash` and triggers `Reload` in Plash's menu bar via `osascript`.

---

## 4. Runtime Theme Switching & New Image Interleaving (`index.html`)

### Theme Selection (0% CPU Polling)
- `isNightMode()` checks `window.matchMedia("(prefers-color-scheme: dark)").matches`.
- `getActiveLibrary()` returns `nightImages` in Dark Mode and `dayImages` in Light Mode.
- A `matchMedia` `"change"` listener (plus a defensive theme check inside `getNextWallpaper()`) calls `switchThemeDeck(newTheme)` immediately when macOS switches between Light and Dark appearance.

### Fisher-Yates Shuffle & Boundary Deduplication
- `shuffle(array)` performs an in-place Fisher-Yates shuffle on a copy of the active library so every wallpaper plays once per cycle without clumping.
- When a deck is exhausted (or on theme switch), if `deck[0] === lastShown` and `deck.length > 1`, `deck[0]` is swapped with another random element to prevent back-to-back repeats.

### How Newly Added Images Are Interleaved (`initDeck`)
When Plash reloads after `sync_day_night.py` updates `index.html`:
1. `initDeck()` reads `wallpaper_theme`, `wallpaper_deck` (remaining unplayed queue), and `wallpaper_library` (snapshot of the previously known `images` array) from `localStorage`.
2. If the theme changed while closed/reloading, it immediately builds a fresh shuffled deck via `switchThemeDeck(currentTheme)`.
3. Otherwise, if a non-empty `savedDeck` exists:
   - **Prune removals**: Filters `savedDeck` to only keep entries still present in the current `images` array.
   - **Detect truly new additions**: Computes `trulyNewImages` as images present in `images` that were **not** in `savedLibrary`. *(Already-played images from the current cycle are not in `savedDeck` and are not in `trulyNewImages`, so they are never re-injected early.)*
   - **Random interleaving**: Shuffles `trulyNewImages` with Fisher-Yates, then splices each new image into `validSavedDeck` at a random index (`0` to `validSavedDeck.length`).
   - **Update snapshot**: Saves the updated `images` array to `wallpaper_library` and `validSavedDeck` to `wallpaper_deck`.

---

## 5. Standard Operator Checklist (When New Images + Lists Arrive)

1. **Check congruence** between `~/Desktop/Asia Pictures`, `/Volumes/iMac Files/Asia Pictures`, and `converted/`.
2. **Convert missing images & sync**:
   - Pass only the new source files (or the folder) to `./add_walls.sh ...`, which converts them to `converted/*.webp` and runs `sync_day_night.py`.
3. **Verify**:
   - Confirm counts match (`Asia Pictures` == `converted/*.webp` == `dayImages + nightImages`).
   - Run the full test suite: `.venv/bin/pytest tests`.
4. **Git commit (when requested)**:
   - Note: `index.html` may have `--skip-worktree` enabled (`git ls-files -v index.html` shows `S`). Temporarily clear it with `git update-index --no-skip-worktree index.html` to stage/commit `index.html`, then restore `--skip-worktree` afterward if desired.
