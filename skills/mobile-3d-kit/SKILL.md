---
name: mobile-3d-kit
description: "Trigger: Blender mobile video, 3D app reel, phone animation, GPU render. Build and verify mobile product videos using the kit."
---

# Mobile 3D kit

## Activation Contract

Use for mobile-app product videos built with Blender and the user's 3D kit.

## Hard Rules

- Use supplied or authorized captures, logos, fonts, and audio only.
- Do not invent product features, use paid services, or publish without approval.
- Never overwrite source projects or final renders without approval.
- Verify the actual GPU using the smoke test; report failures instead of silently falling back.

## Execution Steps

1. Locate the repository at `~/kit-3D-mobile-skills` or ask for its actual path.
   If it is missing, clone `https://github.com/lyonproducer/kit-3D-mobile-skills.git`.
2. Read its `README.md` and `INSTALL-WINDOWS.md`. Check Blender, FFmpeg,
   the available assets and the output destination.
3. Run `blender -b --python-exit-code 1 -P tests/gpu_smoke.py` from the repository.
   Stop if OptiX or the render fails. The test writes to `output/`.
4. Plan the shots with the user, then build a scene using `kit-3d/kit.py` and
   `motion.py` where appropriate. The helpers are not a standalone Dolarify
   project: request missing captures, fonts and other project assets.
5. Render a low-resolution preview first, inspect it, then render the approved
   frames and assemble the video. Verify the result and report paths and settings.

## Output Contract

Return the preview and final paths, resolution, frame rate, GPU backend,
verification results, and any missing assets or limitations.
