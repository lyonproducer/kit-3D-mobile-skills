"""Compose the 25-second vertical cuts using the shared Dolarify outro and audio cues."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dolarify-4-5"))
import edit
import clips
from check import check
from sonido import Film


def run(scene):
    name = scene.BUILD.parent.name.split("-")[-1]
    action = sys.argv[1]
    if action == "clips":
        clips.export(name, scene)
    elif action == "sound":
        mix = Film(569)
        for f, sample, gain in scene.SOUNDS:
            mix.hit(f"cc0/{sample}.ogg", f, gain, keep_before=.16, keep_after=.82)
        for f, air in scene.AIR:
            mix.air(air, f, -9)
        mix.closing()
        mix.render(scene.BUILD / f"{name}.wav", fade_out=.25)
    elif action in ("preview", "clara", "oscura"):
        for edition in (("clara", "oscura") if action == "preview" else (action,)):
            edit.film(name, edition, action == "preview", scene)
            if action != "preview":
                title = scene.BUILD.parent.name
                check(edit.DELIVERY / title / f"{title}-{edition}.mp4", scene.BUILD)
    else:
        raise SystemExit("Expected preview, sound, clara, oscura or clips")
