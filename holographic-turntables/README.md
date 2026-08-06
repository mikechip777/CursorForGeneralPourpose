# Holographic Turntables (7 Objects × 180 Frames)

Identity-locked cyan volumetric holograms above a fixed sci-fi projector. Each object has a complete **360°** turntable at **2° per frame** (180 PNGs), looping seamlessly from `179` → `000`.

## Objects

| Folder | Subject |
|--------|---------|
| `control-console/` | Industrial joystick / gauge / fader control panel |
| `smart-door-lock/` | Smart door lock with camera, sensor, handle, latch |
| `greenhouse/` | Pitched-roof greenhouse with plants and hanging lights |
| `smart-home/` | Two-story smart home with floating IoT icon hexes |
| `lighting-kit/` | Puck light, coiled LED strips, bar strips, cable |
| `solar-power-unit/` | Triple solar panels on inverter / battery base |
| `storage-tank/` | Industrial tank with ribs, pipe ladder, braced stand |

## Frame layout

```
<scene>/
  identity_000.png     # locked identity reference
  frames/
    000.png … 179.png  # turntable (frame N = N × 2°)
  preview/
    contact_sheet.png  # every 10th frame
    preview_loop.mp4   # 30 fps loop
```

Global identity copies also live in `_bases/`.

## Specs

- **Count:** exactly 180 PNG frames per object  
- **Step:** 2° yaw around the hologram local vertical (Z) axis  
- **Resolution:** 1024 × 1024 RGB PNG  
- **Camera / projector / environment:** static  
- **Style:** cyan volumetric wireframe hologram, Iron Man / Cyberpunk / Halo aesthetic  

## Playback

```bash
ffmpeg -framerate 30 -i frames/%03d.png -c:v libx264 -pix_fmt yuv420p turntable.mp4
```
