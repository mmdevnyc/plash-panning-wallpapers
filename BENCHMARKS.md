# Live Walls — Performance Benchmarks

Recorded system-load and rendering benchmarks for `live-walls` on macOS (`5120×2880` 5K Retina, `2560×1440` logical @ 120Hz, Dark Mode).

---

## 1. Live Plash + WebKit System Load (`./benchmark_load.py -n 5`)

Measured on `feature/day-night-theme-sync` (`03b4f95`) with live Plash running:

| Process | PID | Mean %CPU | Med %CPU | Max %CPU | Mem (MB) |
|---|---:|---:|---:|---:|---:|
| `Plash` | 1444 | 3.24% | 3.20% | 3.40% | 40.0 |
| `com.apple.WebKit.GPU` | 1532 | 14.08% | 14.20% | 14.30% | 100.4 |
| `com.apple.WebKit.WebContent` | 1547 | 5.84% | 5.90% | 5.90% | 564.0 |
| **TOTAL** | — | **23.16%** | **23.30%** | **23.40%** | **735.5** |

*Note: `com.apple.WebKit.GPU` holds around ~13–14% (of 1 core) at 15fps `SceneOpticalLens` throttling (down from 47% before the 15fps optimization) and suspends to 0.0% on screen lock/sleep via `visibilitychange`.*

---

## 2. Isolated Cross-Version WebKit Comparison

Measured in isolated `git worktree`s using headless Playwright WebKit (`2560×1440`, `device_scale_factor=2`, Dark Mode, 8 `top` ticks after warm-up) without disturbing live Plash:

| Commit | Version | Mean %CPU | Med %CPU | Max %CPU |
|---|---|---:|---:|---:|
| `e7aea1d` | Pre-15fps (60fps lens + `-webkit-optimize-contrast`) | 5.04% | 5.25% | 5.50% |
| `991d614` | 15fps + `-webkit-optimize-contrast` (before WebKit fix) | 4.17% | 4.30% | 4.40% |
| `57d626f` | Current `HEAD` (15fps + smooth `auto` rendering) | 3.97% | 4.10% | 4.30% |

**Findings:**
- Removing `-webkit-optimize-contrast` (`57d626f` vs `991d614`) added zero CPU overhead (`3.97%` vs `4.17%`).
- 15fps lens throttling (`991d614` / `57d626f` vs `e7aea1d`) consistently lowers CPU vs 60fps.
- *Caveat:* Headless Playwright WebKit does not drive the live 120Hz `WindowServer`/`CoreAnimation` display pipeline, so absolute CPU% is ~4–5% here compared to ~23% in live Plash.

---

## 3. Isolated `SceneOpticalLens` FPS Sweep (`15 fps` vs `8 fps` vs `5 fps`)

Measured in a temporary `git worktree` on `HEAD` in Playwright WebKit (`2560×1440`, `device_scale_factor=2`, Dark Mode):

| Target | Actual renders/sec | Menubar RMSE (frame-to-frame) | Mean %CPU | Med %CPU | Max %CPU |
|---|---:|---:|---:|---:|---:|
| **15 fps** (current) | 16 | 0.568 | 3.90% | 4.05% | 4.20% |
| **8 fps** | 7 | 1.030 | 3.67% | 3.80% | 3.90% |
| **5 fps** | 5 | 0.466 | 3.72% | 3.80% | 4.10% |

**Findings:**
- `8 fps` stays well below the `4.0` visual imperceptibility threshold (`RMSE 1.030`, ~0.4% delta) under the 15px menubar blur while cutting lens redraws roughly in half vs `15 fps`.
- `5 fps` showed no further CPU reduction (`3.72%` vs `3.67%`) while reducing 3s crossfade smoothness (~15 steps vs ~24 at `8 fps`).

---

## Re-running Live Benchmarks

```bash
./benchmark_load.py                  # 10 samples at 1s intervals
./benchmark_load.py -n 20 --json out.json
```
