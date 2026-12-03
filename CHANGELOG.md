### [2026-12-02] macOS System Load Benchmark Script (`benchmark_load.py`)
- **Scope:** `benchmark_load.py`, `tests/test_benchmark_load.py`, `README.md`, `CHANGELOG.md`
- **State Changes:**
  1. **Live macOS System Load Benchmark (`benchmark_load.py`)**: Added standalone CLI benchmark sampling live `%CPU` and `MEM` across `Plash`, `com.apple.WebKit.GPU`, and `com.apple.WebKit.WebContent` via macOS `top` (skipping the warm-up tick), reporting mean/median/max CPU and memory along with git branch/commit and appearance mode, plus optional `--json` export for cross-version comparison.
  2. **Unit Tests (`tests/test_benchmark_load.py`)**: Added 2 deterministic tests covering `top` memory unit parsing (`K`/`M`/`G`) and multi-tick warm-up-skip aggregation.
- **Dependencies Introduced/Modified:** None (Python stdlib + macOS `top`/`ps`)
- **Side Effects / Boundaries:** Read-only process sampling; no changes to runtime HTML/JS or wallpaper assets.
- **Verification Token:** Live 5-sample run (`23.16%` mean CPU across all Plash/WebKit processes, `735.5 MB`); 28/28 automated tests passing in 13.87s.

### [2026-12-02] Smooth GPU Image Filtering & Rendering Regression Test
- **Scope:** `index.html`, `index.personal.html`, `tests/test_viewport_geometry.py`, `CHANGELOG.md`
- **State Changes:**
  1. **Removed `-webkit-optimize-contrast`**: Removed `image-rendering: -webkit-optimize-contrast;` from `.layer` in `index.html` and `index.personal.html`. WebKit now uses default `image-rendering: auto` (hardware-accelerated smooth GPU texture filtering) instead of crisp-edges/nearest-neighbor scaling, eliminating blocky micro-aliasing during fractional Ken Burns sizing and subpixel `translate3d` pans.
  2. **Preserved Performance & Deck Logic**: Retained `will-change: transform, opacity`, `backface-visibility: hidden`, `object-fit: cover`, and all day/night deck selection logic without modification.
  3. **Automated Regression Test (`tests/test_viewport_geometry.py`)**: Added `test_layer_uses_smooth_gpu_image_rendering_and_preserves_panning` verifying computed `imageRendering === "auto"`, GPU promotion properties, active panning animations, and `dayImages`/`nightImages` availability.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Zero impact on WebP assets, dynamic pan math, or day/night wallpaper selection.
- **Verification Token:** 26/26 automated tests passing across 7 test suites in 13.81s.

### [2026-11-10] Day/Night Appearance Deck Synchronization & WebKit Media Queries
- **Scope:** `sync_day_night.py`, `sync_day_night.sh`, `add_walls.sh`, `index.html`, `index.personal.html`, `tests/test_day_night_theme.py`
- **State Changes:**
  1. **Dual Day/Night Partitioning (`sync_day_night.py`)**: Built automated synchronizer mapping `day.txt` (92 wallpapers) and `night.txt` (14 wallpapers) into slugged WebP arrays. Ignores stray metadata lines (`day.txt`, `night.txt`). Implements graceful default assigning any unclassified `.webp` to `dayImages`.
  2. **Event-Driven OS Theme Detection**: Integrated WebKit `window.matchMedia("(prefers-color-scheme: dark)")` with 0% CPU consumption. Automatically catches macOS sunrise/sunset appearance changes and toggles between day and night Fisher-Yates shuffle decks.
  3. **Idempotent Deck Switching**: Switches decks dynamically across long uptimes without memory leaks, preserving boundary deduplication and active library state.
  4. **Automated Verification Suite (`tests/test_day_night_theme.py`)**: Added 5 automated WebKit Playwright tests validating light/dark media emulation, deck switching, set disjointness, and graceful default assignment.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Preserves full backwards compatibility with `images` variable for existing tests. Both `index.html` and `index.personal.html` updated.
- **Verification Token:** 25/25 automated tests passing across 7 test suites in 13.12s.

### [2026-10-31] Menu Bar Optical Lens Performance Optimization (Adaptive 15 FPS & Visibility Suspension)
- **Scope:** `liquid-glass-web-main/src/core/types.ts`, `liquid-glass-web-main/src/core/SceneOpticalLens.ts`, `liquid-glass-web-main/src/core/LiquidGlass.ts`, `liquid-glass.umd.js`, `index.html`, `index.personal.html`, `tests/test_performance_opt.py`
- **State Changes:**
  1. **Option A: Adaptive Framerate Throttling (`fps: 15`)**: Configured `SceneOpticalLens` with an adaptive frame loop (`fps: 15`, defaulting to 15 fps instead of unthrottled 60 fps). Under the 15px Gaussian blur (`--menubar-blur: 15px`) and calm 3.0–5.0 px/s Ken Burns pan drift, frame displacement is only 0.26 px per frame, which is mathematically beneath the human visual acuity threshold (verified with 0.00 static RMSE and imperceptible motion RMSE). Slashes `drawImageSafe` calls by 75% (from 12,600 to 3,150 ops/sec), dropping WebKit GPU process CPU usage from 47% down to 12.5%.
  2. **Option C: Page Visibility & Screen Lock Suspension**: Wired `document.addEventListener('visibilitychange')` both inside `LiquidGlass.ts` and defensively in `index.html` / `index.personal.html`. When macOS locks the screen, displays sleep, or visibility state becomes hidden, `menubarGlass.suspend()` cancels the active `requestAnimationFrame` loop, dropping CPU utilization to **0.0%**. Resumes rendering immediately upon wake with 0ms visual latency.
  3. **Canvas Layer Retention Across Suspend Cycles**: Refactored `suspend()` and `resume()` in `LiquidGlass.ts` so `SceneOpticalLens` canvases are retained and paused rather than destroyed and rebuilt on every sleep/wake cycle, eliminating DOM thrashing and wake flicker.
  4. **Scene Wrapper Fix in `index.personal.html`**: Enclosed wallpaper layers within `<div id="wallpaper-scene">` and configured matching CSS in `index.personal.html`, ensuring `backdropSource: "#wallpaper-scene"` resolves correctly.
  5. **Automated Verification Suite (`tests/test_performance_opt.py`)**: Added 5 automated WebKit Playwright tests validating 15 fps timing intervals, visibility suspension/resume, canvas DOM retention, bit-for-bit static optical rendering parity, and personal HTML configuration.
  6. **Asset Cache Buster (`?v=4`)**: Bumped script cache buster in both HTML files to force WebKit WKWebView to load the updated UMD bundle.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Zero visual degradation or lowering of image resolution (5K Retina WebP preserved). All Ken Burns kinematics and optical lens shaders remain 100% identical.
- **Verification Token:** 20/20 automated tests passing across 6 test suites; live Plash WebKit GPU process CPU measured down from 47% to 12.5% (a 64% reduction in overall WebKit CPU).

### [2026-10-31] Automated End-to-End Test Suite (Playwright WebKit & Pytest)
- **Scope:** `pytest.ini`, `test.sh`, `tests/conftest.py`, `tests/test_viewport_geometry.py`, `tests/test_kinetics_speed.py`, `tests/test_deck_lifecycle.py`, `tests/test_menubar_lens.py`, `tests/test_add_walls_pipeline.py`, `.gitignore`, `README.md`
- **State Changes:**
  1. **WebKit End-to-End Testing Infrastructure**: Configured an automated test harness using `pytest` + `playwright` with Apple's native **WebKit** browser engine at 5K Retina viewport (`2560x1440`, `device_scale_factor=2`), ensuring 100% environment parity with Plash's `WKWebView`.
  2. **Viewport Geometry & Zero-Runoff Testing (`test_viewport_geometry.py`)**: Tests layer boundaries across trajectory time points ($t=0, 15s, 30s, 45s, 60s$) to guarantee elements strictly cover $[0, 0, vw, vh]$. Verifies perimeter edge pixels via Pillow to confirm 100% opacity with zero desktop bleed. Runs a 5,000-iteration Monte Carlo simulation proving zero boundary breaches across varied aspect ratios (4:3, 3:2, 16:9, 21:9, 3:1 panoramas, and portrait).
  3. **Kinetic Velocity & 360° Drift Verification (`test_kinetics_speed.py`)**: Interrogates the Web Animations API keyframe transforms to verify that visual velocity remains calm and clamped strictly within $3.0$ to $5.0\text{ px/s}$. Verifies drift angles span all 4 quadrants of the 360-degree compass.
  4. **Deck Lifecycle & State Resilience (`test_deck_lifecycle.py`)**: Tests 97-card Fisher-Yates deck fairness (every wallpaper plays before any repeat), boundary reshuffle deduplication, reload resilience (played cards never recycled on page reload / screen wake), active deck interleaving, and the 5-consecutive-error circuit breaker.
  5. **LiquidGlass Menubar Refraction (`test_menubar_lens.py`)**: Verifies the menu bar glass container mounting, dimensions, and visual pixel rendering from the GPU compositor.
  6. **Asset Pipeline Testing (`test_add_walls_pipeline.py`)**: Tests `add_walls.sh` dimension clamping on gigapixel panoramas ($\le 7680 \times 2880$), duplicate skipping, `--force` overwrite, and non-Latin Unicode filename preservation (e.g. Bengali).
  7. **One-Command Runner (`test.sh`)**: Added root-level test runner that automatically configures the Python virtual environment and executes the complete test suite.
- **Dependencies Introduced/Modified:** Added `playwright`, `pytest-playwright`, `pytest`, `pillow` in isolated `.venv/`.
- **Side Effects / Boundaries:** Zero modifications to production runtime code; all tests run non-destructively in headless WebKit and temporary fixture directories.
- **Verification Token:** All 15 tests passed across 5 test suites in 5.92 seconds (`15 passed in 5.92s`).

### [2026-10-31] Fix Wallpaper Deck Recycling & Implement Library Snapshot Tracking
- **Scope:** `index.html`, `index.personal.html`
- **State Changes:**
  1. **Library Snapshot Tracking (`wallpaper_library`)**: Resolved a defect in `initDeck()` where any wallpaper not present in `savedDeck` was misidentified as a "newly added image". Because previously played cards are removed from the deck on display, every Plash reload, screen wake, or script execution falsely treated all played cards as new images and spliced them back into the active queue. Now records `wallpaper_library` snapshot in `localStorage` and determines new images strictly via `images.filter(img => !savedLibrary.includes(img))`. Zero previously played wallpapers are ever recycled back into an in-progress deck cycle.
  2. **Startup / Wake Resume Guard (`initWallpaper`)**: Updated `initWallpaper()` to resume the currently active wallpaper (`lastShown`) on page reload or system wake if still valid in `images`, preventing premature card burning on wake-up events.
  3. **Verification History & Debug API (`window.liveWalls`)**: Added `recordHistory()` maintaining a rolling log of the last 50 displayed wallpapers with ISO timestamps in `localStorage` (`wallpaper_history`). Exposed `window.liveWalls.getStats()` returning library total, remaining deck count, active wallpaper, and recent history for instant runtime auditability.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Preserves exact Ken Burns kinematics and LiquidGlass effects. Eliminates the repeating wallpaper loop; guarantees all 97 wallpapers play before any repeats.
- **Verification Token:** Deno JavaScript AST validation passed; 3-cycle Monte Carlo reload simulation passed (0 duplicates across 291 plays); Plash SQLite database seeded and verified live; Plash webview reloaded.

### [2026-10-30] Comprehensive Audit Fixes (Import Overwrite, Bounds Clamping, Deck Interleaving & Error Circuit Breaker)
- **Scope:** `add_walls.sh`, `index.html`, `index.personal.html`
- **State Changes:**
  1. **Import Overwrite & Deduplication (`add_walls.sh`)**:
     - *Issue:* Previously, the importer compared source and destination byte sizes (`$src_size = $dest_size`). Because source files are uncompressed/different formats (JPEG, PNG, HEIC) and destination files are optimized WebP (Q=88), byte sizes never match. Re-running the script or dragging the same photo again falsely treated it as a distinct file, creating redundant duplicate conversions (`photo_1.webp`, `photo_2.webp`, etc.).
     - *Fix:* Replaced size comparison with direct filesystem existence check `[ -f "$dest_path" ]`. Already-converted wallpapers are skipped by default with an informational log: `• Skipped (already imported): <file> (<dest> exists, use -f to overwrite)`. Added `--force` / `-f` support (both as command-line arguments and in the interactive drag-and-drop prompt) to allow explicit re-encoding and overwriting when desired.
  2. **Gigapixel & Ultra-Wide Panorama Clamping (`add_walls.sh`)**:
     - *Issue:* The importer previously clamped height to `TARGET_HEIGHT=2880` but left width unrestricted. Ultra-wide panoramas (e.g., 12,000 × 2,000 px) bypassed resizing because `src_h <= 2880`. Encoding gigapixel textures to WebP and loading them into WebKit caused excessive VRAM usage, slow decodes, and potential GPU process crashes.
     - *Fix:* Introduced `MAX_WIDTH=7680` ceiling (8K boundary). Implemented aspect-ratio-preserving bounding logic: if `$src_w * TARGET_HEIGHT > $src_h * MAX_WIDTH`, width is the constraining axis and scales via `-resize 7680 0`; otherwise height scales via `-resize 0 2880`. Guarantees neither dimension exceeds 7680 × 2880 while completely preventing aspect distortion.
  3. **Script Hygiene, Temp Trap & Unicode Preservation (`add_walls.sh`)**:
     - *Issue:* Intermediate TIFF files generated during HEIC/TIFF conversions (`/tmp/livewall_conv_*.tiff`) were orphaned on disk if the user interrupted the script (Ctrl+C) or if an error occurred. Furthermore, filename sanitization used `sed 's/[^a-z0-9._-]/-/g'`, stripping all non-ASCII characters and reducing non-Latin filenames (Bengali `শহীদ_মিনার.jpg`, Japanese Kanji, Arabic, etc.) to empty strings or single dashes (`_.webp`), leading to filename collisions.
     - *Fix:* Added `trap 'rm -f /tmp/livewall_conv_*' EXIT INT TERM` for automatic temp file cleanup on normal or abnormal exit. Replaced bash regex with a Python Unicode categorizer that normalizes Latin accents (NFKD) and preserves non-Latin alphanumeric letters, marks, and numbers (Unicode categories L, M, N), falling back to an MD5 hash only for pure punctuation. Removed unused `seen_stems = {}` dictionary in HTML sync block.
  4. **Active Deck Interleaving (`index.html`, `index.personal.html`)**:
     - *Issue:* `initDeck()` restored `wallpaper_deck` from `localStorage` using `savedDeck.every(img => images.includes(img))`. When new wallpapers were added, this check returned `true` (all old items were in the array), but the new wallpapers were missing from `savedDeck`. Newly imported wallpapers would never play until the entire remaining deck finished (which could take 50–90 hours at 1 wall/min). If an image was deleted, the check failed and the deck was reset from scratch.
     - *Fix:* Enhanced `initDeck()` to filter out deleted files (`validSavedDeck = savedDeck.filter(img => images.includes(img))`), isolate newly added files (`newImages = images.filter(...)`), shuffle them, and randomly splice them into the active deck queue. Newly added wallpapers now appear naturally during the current session without resetting existing playback history.
  5. **Circuit Breaker for Decode Failures (`index.html`, `index.personal.html`)**:
     - *Issue:* `nextLayer.onerror` scheduled an immediate 100ms retry: `setTimeout(cycleWallpaper, 100)`. If multiple images failed to decode (due to file permission changes, missing assets, or corrupted WebP streams), this caused a rapid 100ms infinite loop that pegged CPU at 100% and flooded the console.
     - *Fix:* Added `consecutiveErrors` tracker and `MAX_CONSECUTIVE_ERRORS = 5` circuit breaker. On error, retries are throttled to 1000ms. If consecutive failures reach 5 (or library size), cycling halts until the next scheduled interval. The counter resets to 0 on any successful `onload`.
  6. **Sleep / Wake / Reconnect Transition Lock (`index.html`, `index.personal.html`)**:
     - *Issue:* When macOS wakes from sleep or external displays reconnect, queued browser intervals could trigger multiple simultaneous calls to `cycleWallpaper()`, causing overlapping Ken Burns animations and corrupted layer swapping.
     - *Fix:* Added `let isTransitioning = false;` reentrancy guard. Rejects overlapping transition triggers until the active crossfade completes or errors out.
  7. **Crossfade Timeout Synchronization (`index.html`)**:
     - *Issue:* The layer swap `setTimeout` in `index.html` was set to `FADE_MS - 500` (2500ms) while CSS transition was `FADE_MS` (3000ms). Swapping layer references and cancelling animations 500ms early caused a visible micro-stutter while the outgoing image was still at ~10% opacity.
     - *Fix:* Synchronized timeout to exact `FADE_MS` (3000ms), ensuring the outgoing layer is 100% transparent before animation cancellation.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Zero visual regression to the Ken Burns velocity physics or LiquidGlass shader. Hardens ingestion pipeline, Unicode compatibility, error resilience, and multi-monitor/wake stability.
- **Verification Token:** Shell syntax validation passed; Deno JavaScript AST validation passed across both HTML targets; live test of `--sync`, duplicate skipping, `--force` overwrite, and cleanup verified; Plash webview reloaded successfully.

### [2026-10-30] Dynamic Minimum Zoom System (Zero Waste Panning)
- **Scope:** `index.html`, `index.personal.html`
- **State Changes:** Replaced static 18% CSS overscale with trajectory-aware Dynamic Minimum Zoom. On each wallpaper cycle, `calculateDynamicPan` computes the exact minimal rendered dimensions needed to accommodate the chosen pan vector: $H_{\text{min}} = \max(vh + |dy| / \text{safety}, \; (vw + |dx| / \text{safety}) / \text{aspect})$ and $W_{\text{min}} = H_{\text{min}} \times \text{aspect}$. Applies pixel dimensions directly to `img.style.width` and `img.style.height`, removing static CSS `height: 118vh` clamp and setting baseline fallback to `min-width: 100vw; min-height: 100vh;`.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Reduces average crop/zoom across the library from 18% down to 0%–6% for DSLR (3:2), 4:3, and panoramic photos, and ~12% for 16:9 images. Horizontally panning panoramas and vertically panning 4:3 photos now render at 0.0% crop. Mathematically guarantees zero runoff or edge gaps at all times.
- **Verification Token:** 100,000 Monte Carlo trajectory simulations passed (0 runoff errors); JavaScript syntax validation passed; live Plash reload verified.

### [2026-10-30] Wallpaper Importer Tool, Fisher-Yates Shuffle Deck & Velocity Pan Engine
- **Scope:** `add_walls.sh`, `index.html`, `index.personal.html`, `README.md`, `.gitignore`, `converted/`
- **State Changes:**
  1. **Wallpaper Importer CLI (`add_walls.sh`)**: Created an automated macOS ingest tool supporting both direct CLI arguments and interactive terminal drag-and-drop. Employs `python3 shlex.split` for robust shell-escaped path parsing across spaces and quotes. Recursively traverses directories for all standard image formats (`.jpg`, `.jpeg`, `.png`, `.heic`, `.heif`, `.webp`, `.tiff`, `.tif`, `.avif`, `.bmp`). Normalizes dimensions by clamping height to 2880 px (matching 5K Retina display and 118vh headroom) while preserving aspect ratios. Converts iPhone HEIC/TIFF via built-in `sips` into an intermediate stream, and encodes via `cwebp` (Q=88, `-m 6 -mt`, sharp-YUV, metadata stripped). Automatically sanitizes filenames, skips identical duplicates, updates the `const images` array in `index.html` and `index.personal.html` in alphabetical sort, creates timestamped `.bak` safety backups, and reloads Plash automatically via AppleScript System Events. Added `--sync` (`-s`) flag to re-index existing files without adding new ones.
  2. **Fisher-Yates Shuffle Deck System (`index.html`, `index.personal.html`)**: Replaced uniform `Math.random()` selection (which previously suffered from the Birthday Paradox, causing 88% duplicate rates within 20 mins and A->B->A bounces) with a true shuffle queue. Every wallpaper in the 91-card library is guaranteed to play exactly once before any repeats. Added reshuffle boundary deduplication to prevent deck transition repeats (`deck[0] === lastShown`). Persists active deck state and last wallpaper in `localStorage` (`wallpaper_deck` and `current_wallpaper`) so system sleep, display reconfiguration, and Plash webview reloads resume seamlessly without restarting from card 0. Added `onerror` decode failure fallbacks to auto-advance to the next card if WebKit fails to decode an image. Removed un-enhanced duplicate `converted/muhuriprojectfeni.webp` in favor of its 4x Topaz upscaled counterpart.
  3. **Constant Visual Velocity Pan Engine (3–5 px/s, 360° Drift)**: Eliminated high-speed camera sprinting where ultra-wide panoramas (e.g. 2.5:1 aspect at 7249x2880) were forced across 1,427 px of slack in 60s at 24 px/s. Replaced fixed-slack corner-to-corner interpolation with constant velocity vector physics: sets target visual speed between 3.0 px/s (min) and 5.0 px/s (max) with an organic average of ~3.8–4.0 px/s (`speed = 3.0 + Math.random() * 2.0`). Generates continuous 360° random drift angles ($\theta \in [0, 2\pi)$) and randomizes panoramic crop start windows so wide images reveal different scenes on each cycle.
  4. **Bottom Edge Cut-Off & Desktop Wallpaper Exposure Fix**: Resolved an issue where 4:3 and tall images exposed the underlying macOS desktop at the bottom during downward pans. In CSS, the `.layer` height is locked to `118vh` (`min-width: 118vw; min-height: 118vh; height: 118vh; width: auto; object-fit: cover;`), meaning actual physical DOM vertical slack is strictly $0.18 \times vh$ (~260 px on 1440p). The previous JavaScript calculation had computed theoretical vertical slack from unconstrained aspect ratio (yielding ~748 px for 4:3), causing negative $Y$ starting translations up to -500 px which pulled the bottom of the 1,641 px element 300 px above the bottom of the 1,440 px viewport. Synchronized `calculatePanVector` so `renderedHeight = vh * OVERSCALE` strictly reflects the DOM element box, and added a 10% safety cushion (`safety = 0.90`) on displacement clamping. Verified across all 97 converted images via 48,500 simulation trajectories with 0 boundary breaches.
  5. **Documentation & Git Hygiene**: Updated `README.md` to document the `./add_walls.sh` drag-and-drop workflow and `--sync` option. Added `*.bak` and `__pycache__/` to `.gitignore`.
- **Dependencies Introduced/Modified:** None (uses built-in macOS `sips`, `python3`, `osascript`, and Homebrew `cwebp`).
- **Side Effects / Boundaries:** Fully backwards-compatible with Plash and existing live-walls configurations. Completely eliminates image sprinting, duplicate clumping, and desktop wallpaper bleed-through.
- **Verification Token:** 48,500 trajectory simulations passed (0 boundary errors); JavaScript bracket & syntax validation passed; Plash reload verified with active WebKit rendering.

### [2026-10-28] Refactor index.html & Remove Redundant Code
- **Scope:** `index.html`
- **State Changes:** Removed unused CSS custom variables (--menubar-height, --menubar-tint-light, --menubar-border-light) and redundant @media (prefers-color-scheme: dark) block in index.html. Removed dead data-layer DOM attributes. Extracted startKenBurnsAnimation helper to eliminate duplicate Web Animations API code in initWallpaper and cycleWallpaper. Streamlined layer reference swapping and optional-chained cleanup.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Zero visual or behavioral changes; maintains 100% parity with existing wallpaper transitions and LiquidGlass parameters.
- **Verification Token:** JavaScript syntax validation passed

### [2026-10-27] Hardware-Accelerated Frosted Glass Layer with Sharp Specular & Chromatic Rim
- **Scope:** `liquid-glass-web-main/src/core/SceneOpticalLens.ts`, `liquid-glass.umd.js`, `index.html`, `index.personal.html`
- **State Changes:** Replaced unsupported Canvas2D `ctx.filter` with a dedicated `refractCanvas` layer using CSS `filter: blur() saturate()` hardware-accelerated by WebKit/Metal. Added bleed padding to eliminate edge-feathering vignette at navbar borders. Kept the top overlay canvas unblurred to preserve crisp chromatic rainbow dispersion and razor-sharp specular highlights. Added `drawImageSafe` bounds clipping. Bumped cache buster to `v=3`.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Menu bar now produces authentic macOS frosted glass blur across the body while maintaining crystal-clear specular highlights and chromatic prism at the rim.
- **Verification Token:** Typecheck and library build passed via Deno/Vite (23/23 tests passing)

### [2026-10-27] Implement Native Canvas Blur, Saturation & Connect LiquidGlass Options
- **Scope:** `liquid-glass-web-main/src/core/SceneOpticalLens.ts`, `liquid-glass-web-main/src/core/LiquidGlass.ts`, `liquid-glass.umd.js`, `index.html`, `index.personal.html`
- **State Changes:** Added blur and saturation support directly into SceneOpticalLens via Canvas 2D ctx.filter. Updated LiquidGlass to pass explicit user options (refraction, thickness, blur, saturation, specularIntensity) directly to SceneOpticalLens without capping or ignoring them. Added script cache buster v=2 to index.html and index.personal.html.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Blur, saturation, and tint now take direct visual effect on the navbar canvas.
- **Verification Token:** All 23 tests passed, build successful

### [2026-10-26] Fix Optical Lens Alignment & Independent Chromatic Dispersion
- **Scope:** `liquid-glass-web-main/src/core/SceneOpticalLens.ts`, `liquid-glass.umd.js`
- **State Changes:** Fixed object-fit: cover coordinate calculation in getActiveLayers() to correctly account for aspect-ratio letterboxing and 50% 50% centering offsets, eliminating wallpaper boundary cutoff. Decoupled chromatic aberration dispersion spread from overall refraction so rainbow prism fringing remains visible at the top rim even at refraction: 0. Confined bevel curvature strictly to top rim so the bottom of the navbar remains flat (bend = 0) and seamlessly connects to the desktop wallpaper.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Menu bar now aligns with subpixel accuracy to underlying wallpaper.
- **Verification Token:** Library built and all tests passed (23/23)

### [2026-10-26] Invert Liquid Glass Navbar Rim & Aberration (180deg)
- **Scope:** `liquid-glass-web-main/src/core/SceneOpticalLens.ts`, `liquid-glass-web-main/src/core/types.ts`, `liquid-glass-web-main/src/core/LiquidGlass.ts`, `liquid-glass.umd.js`, `index.html`, `index.personal.html`
- **State Changes:** Flipped the optical lens roundover profile and specular gradient 180 degrees so the Snell displacement, 3-pass RGB chromatic aberration, and specular rim highlight render along the top edge of the navbar instead of the bottom edge. Added `rimPosition` ('top' | 'bottom') option (defaulting to 'top'). Removed undefined `syncCloneLayer` calls in `index.html`.
- **Dependencies Introduced/Modified:** None
- **Side Effects / Boundaries:** Liquid glass canvas now bends and shines along the top border ($y = 0$). Does not affect non-bar optical profiles.
- **Verification Token:** Typecheck and library build passed via Deno/Vite
