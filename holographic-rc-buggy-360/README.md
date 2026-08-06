# Holographic RC Off-Road Buggy — 360° Turntable

Exactly **36** lossless PNG frames of a cyan volumetric hologram RC buggy rotating 360° above a fixed futuristic projector.

## Frames

| File | Angle | View |
|------|-------|------|
| `000.png` | 0° | Front-left 3/4 |
| `001.png` … `008.png` | 10° … 80° | Rotating toward left profile |
| `009.png` | 90° | Left profile |
| `010.png` … `017.png` | 100° … 170° | Rotating toward rear |
| `018.png` | 180° | Rear |
| `019.png` … `026.png` | 190° … 260° | Rotating toward right profile |
| `027.png` | 270° | Right profile |
| `028.png` … `034.png` | 280° … 340° | Rotating toward front |
| `035.png` | 350° | Nearly back to start (seamless loop with `000.png`) |

## Specs

- **Resolution:** 1536 × 1024 PNG (RGB)
- **Step:** 10° yaw around the vehicle vertical axis
- **Camera / projector / background:** static
- **Loop:** `035` → `000` is seamless for sprite / flipbook playback

## Preview

- `preview/contact_sheet_360.png` — all 36 frames
- `preview/preview_loop.mp4` — 12 fps turntable preview

## Playback example

```bash
ffmpeg -framerate 12 -i %03d.png -c:v libx264 -pix_fmt yuv420p turntable.mp4
```
