# Mobile 3D kit for Rakazo

A portable copy of the existing Dolarify 3D helpers and an agent skill for
building and rendering mobile product videos with Blender.

Start with [Windows, Docker, Rakazo and NVIDIA installation](INSTALL-WINDOWS.md).
For the agent contract, see [AGENTS.md](AGENTS.md) and
[the skill](skills/mobile-3d-kit/SKILL.md).

## What's included

- `kit-3d/`: the existing Python helpers and two stage images. `kit.py` defaults
  to Metal on macOS and OptiX elsewhere; set `KIT_3D_DEVICE` to override it.
- `skills/mobile-3d-kit/`: instructions importable through Rakazo's GitHub
  skills browser.
- `tests/gpu_smoke.py`: a minimal Cycles GPU render.
- `ai-first/`: a reusable bot brief.

## Important limitations

This is a kit, not the original Dolarify projects. Some helpers refer to
`captura/`, `dolarify-motion-test/` or `dolarify-4-5/` alongside `kit-3d/`.
Those private project files, fonts, captures and sound assets are not included.
Provide authorized assets and adapt the project paths before using those helpers.
The GPU smoke test does not need them.

Rakazo's GitHub skill import and a ZIP extraction are different operations:
import the skill through Rakazo, and separately clone or extract this repository
into a location the bot can access. A skill alone does not install Blender.
