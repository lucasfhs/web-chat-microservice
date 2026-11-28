#!/usr/bin/env python3
"""Compose real browser screenshots into captioned, looping portfolio GIFs."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
CAPTURE = HERE / ".capture"
DEST = HERE.parent
SIZE = (1280, 1000)
ACCENT = "#34d399"
WHITE = "#f1f5f9"
MUTED = "#9aa7b8"
SECTIONS = ["acesso", "conversas", "tempo-real", "leitura",
            "grupos", "membros", "grupo-ao-vivo", "tema"]
NAMES = ["Acesso", "Conversas", "Tempo real", "Leitura",
         "Grupos", "Membros", "Grupo ao vivo", "Tema"]


def font(size, bold=False):
    override = os.environ.get("PREVIEW_FONT_BOLD" if bold else "PREVIEW_FONT")
    candidates = [
        override,
        f"/usr/share/fonts/google-noto/NotoSans-{'Bold' if bold else 'Regular'}.ttf",
        f"/usr/share/fonts/truetype/noto/NotoSans-{'Bold' if bold else 'Regular'}.ttf",
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
        f"/usr/share/fonts/liberation-sans-fonts/LiberationSans-{'Bold' if bold else 'Regular'}.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    raise RuntimeError("Install Noto Sans or set PREVIEW_FONT and PREVIEW_FONT_BOLD.")


FONTS = {key: font(*value) for key, value in {
    "tag": (14, True), "title": (38, True), "body": (19, False),
    "tiny": (14, False), "nav": (14, True), "chrome": (13, False),
}.items()}


def background():
    image = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(image)
    for y in range(SIZE[1]):
        t = y / SIZE[1]
        draw.line((0, y, SIZE[0], y), fill=(
            round(12 - 5*t), round(20 - 9*t), round(32 - 12*t)))
    for x in range(0, SIZE[0], 48):
        draw.line((x, 0, x, 150), fill="#16233a")
    for y in range(0, 150, 48):
        draw.line((0, y, SIZE[0], y), fill="#16233a")
    draw.line((40, 150, 1240, 150), fill="#26354f")
    return image


BG = background()


FRAME_MS = 40  # 25 fps: every frame of motion lasts exactly 40 ms.
GLIDE_FRAMES = 8  # cursor moves take 320 ms
FADE_FRAMES = 8  # section transitions take 320 ms
PULSE_FRAMES = 6  # click ripples take 240 ms


def compose(scene, series, progress, pointer=None, ring=None):
    image = BG.copy()
    draw = ImageDraw.Draw(image)
    tag, title, description = scene["labels"]
    draw.rounded_rectangle((40, 24, 47, 44), radius=3, fill=ACCENT)
    draw.text((59, 23), tag, font=FONTS["tag"], fill=ACCENT)
    draw.text((40, 54), title, font=FONTS["title"], fill=WHITE)
    draw.text((42, 113), description, font=FONTS["body"], fill=MUTED)
    draw.rounded_rectangle((1050, 22, 1240, 50), radius=14,
                           fill="#13263a", outline="#25415c")
    draw.ellipse((1064, 32, 1072, 40), fill=ACCENT)
    draw.text((1082, 25), "PREVIEW DO PROJETO", font=FONTS["tiny"], fill=WHITE)

    # Editorial browser frame, not a fictional hosted URL.
    image.paste(FRAME_LAYER, (0, 0), FRAME_LAYER)
    draw = ImageDraw.Draw(image)
    split = len(scene["images"]) > 1
    address = f"localhost   /   bytetalk   {scene['route']}"
    if split:
        address += "   ·   2 sessões"
    draw.text((370, 175), address, font=FONTS["chrome"], fill=MUTED)
    draw.text((1104, 175), "EXECUÇÃO LOCAL", font=FONTS["chrome"], fill=MUTED)
    for i, name in enumerate(scene["images"]):
        with Image.open(CAPTURE / name) as screenshot:
            image.paste(screenshot.convert("RGB"), (40 + i*600, 204))
    if split:
        draw.rectangle((639, 204, 640, 923), fill="#0b111b")

    if pointer:
        x, y = 40 + pointer["x"], 204 + pointer["y"]
        if ring:
            radius, alpha = ring
            overlay = Image.new("RGBA", SIZE, (0, 0, 0, 0))
            ImageDraw.Draw(overlay).ellipse(
                (x-radius, y-radius, x+radius, y+radius),
                fill=(52, 211, 153, round(alpha*0.2)),
                outline=(52, 211, 153, alpha), width=3)
            image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(image)
        draw.polygon([(x, y), (x+2, y+24), (x+9, y+18), (x+15, y+30),
                      (x+21, y+27), (x+14, y+16), (x+24, y+15)],
                     fill=WHITE, outline="#0b111b", width=2)

    draw = ImageDraw.Draw(image)
    draw.text((42, 937), scene["note"], font=FONTS["tiny"], fill=MUTED)
    series_width = draw.textlength(series, font=FONTS["tiny"])
    draw.text((1238-series_width, 937), series, font=FONTS["tiny"], fill=MUTED)
    selected = "acesso" if scene["section"] == "closing" else scene["section"]
    step = 1200 // len(SECTIONS)
    for i, (section, name) in enumerate(zip(SECTIONS, NAMES)):
        x = 40 + i*step
        width = step - 14
        active = section == selected
        draw.rounded_rectangle((x, 976, x+width, 979), radius=1, fill="#22324a")
        if active:
            draw.rounded_rectangle((x, 976, x+max(2, int(width*progress)), 979),
                                   radius=1, fill=ACCENT)
        draw.text((x, 956), name, font=FONTS["nav"], fill=ACCENT if active else "#61718a")
    return image


def frame_layer():
    # The shadowed browser frame never changes, so it is drawn once.
    layer = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (37, 173, 1243, 933), radius=16, fill=(0, 0, 0, 120))
    layer = Image.alpha_composite(layer, shadow.filter(ImageFilter.GaussianBlur(9)))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((39, 167, 1241, 925), radius=12,
                           fill="#1b2433", outline="#364257", width=1)
    for x, color in [(59, "#fb7771"), (79, "#f2c765"), (99, "#62d79b")]:
        draw.ellipse((x, 181, x+9, 190), fill=color)
    draw.rounded_rectangle((350, 175, 930, 197), radius=5, fill="#111a27")
    return layer


FRAME_LAYER = frame_layer()
STATIC_RING = (22, 200)


def frames_of(seconds):
    return max(1, round(seconds * 1000 / FRAME_MS))


def ease(t):
    return t*t*(3-2*t)


def render(name, scenes, series):
    """Lay every scene on a 40 ms grid and encode the result as a 25 fps GIF."""
    workdir = CAPTURE / "frames" / Path(name).stem
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)
    timeline = []  # (png path, duration in ms)

    def emit(image, frames):
        path = workdir / f"{len(timeline):05d}.png"
        image.save(path, compress_level=1)
        timeline.append((path, frames * FRAME_MS))
        return image

    total_by_section = {}
    for scene in scenes:
        total_by_section[scene["section"]] = (
            total_by_section.get(scene["section"], 0) + scene["seconds"])
    previous_scene = None
    previous_frame = None
    section_elapsed = 0
    for scene in scenes:
        if previous_scene and previous_scene["section"] != scene["section"]:
            section_elapsed = 0
        section_elapsed += scene["seconds"]
        progress = section_elapsed / total_by_section[scene["section"]]
        hold = frames_of(scene["seconds"])
        pointer = scene["pointer"]
        previous_pointer = previous_scene and previous_scene["pointer"]
        changed = previous_scene and (
            previous_scene["section"] != scene["section"] or
            len(previous_scene["images"]) != len(scene["images"]))
        clicked = bool(pointer and pointer["clicked"])
        # A click ripples once; frames that keep the same click show a steady ring.
        same_click = (clicked and previous_pointer and previous_pointer["clicked"] and
                      abs(previous_pointer["x"]-pointer["x"]) < 2 and
                      abs(previous_pointer["y"]-pointer["y"]) < 2)
        moved = (not changed and previous_pointer and pointer and
                 max(abs(previous_pointer["x"]-pointer["x"]),
                     abs(previous_pointer["y"]-pointer["y"])) >= 4)
        final = compose(scene, series, progress, pointer,
                        STATIC_RING if clicked else None)
        if changed:
            for step in range(1, FADE_FRAMES + 1):
                emit(Image.blend(previous_frame, final, ease(step / (FADE_FRAMES + 1))), 1)
            hold = max(1, hold - FADE_FRAMES)
        elif moved:
            for step in range(1, GLIDE_FRAMES + 1):
                t = ease(step / (GLIDE_FRAMES + 1))
                cursor = {key: previous_pointer[key] + (pointer[key]-previous_pointer[key])*t
                          for key in ("x", "y")}
                emit(compose(previous_scene, series, progress, cursor), 1)
            hold = max(1, hold - GLIDE_FRAMES)
        if clicked and not same_click and hold > 1:
            pulses = min(PULSE_FRAMES, hold - 1)
            for step in range(pulses):
                t = (step + 1) / (pulses + 1)
                ring = (round(8 + 24*ease(t)), round(230 - 120*t))
                emit(compose(scene, series, progress, pointer, ring), 1)
            hold -= pulses
        previous_frame = emit(final, hold)
        previous_scene = scene

    # The concat demuxer keeps each frame's duration; FFmpeg then builds one shared
    # palette (no dithering keeps text clean) and stores only changed rectangles.
    listing = workdir / "frames.txt"
    lines = []
    for path, duration in timeline:
        lines += [f"file '{path.name}'", f"duration {duration/1000:.3f}"]
    lines.append(f"file '{timeline[-1][0].name}'")
    listing.write_text("\n".join(lines) + "\n")
    target = DEST / name
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-filter_complex",
                    "[0:v]split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];"
                    "[b][p]paletteuse=dither=none:diff_mode=rectangle",
                    "-fps_mode", "passthrough", "-loop", "0", str(target)], check=True)
    shutil.rmtree(workdir)

    with Image.open(target) as gif:
        durations = []
        for i in range(gif.n_frames):
            gif.seek(i)
            durations.append(gif.info.get("duration", 0))
        assert gif.info.get("loop") == 0
        assert gif.size == SIZE and gif.n_frames > 1
    assert all(d % FRAME_MS == 0 for d in durations), f"{name}: off-grid frame durations"
    assert target.stat().st_size < 10*1024*1024, f"{target.name} exceeds 10 MiB."
    total = sum(durations)
    motion = sum(1 for d in durations if d == FRAME_MS)
    print(f"{name}: {total/1000:.2f}s, {len(durations)} frames, "
          f"{motion} at 40 ms (25 fps), {target.stat().st_size/1024/1024:.2f} MiB")
    return {"file": name, "duration_seconds": total/1000, "frames": len(durations),
            "frames_at_25fps": motion, "frame_ms": FRAME_MS,
            "bytes": target.stat().st_size, "width": SIZE[0], "height": SIZE[1]}


def main():
    scenes = json.loads((CAPTURE / "scenes.json").read_text())
    result = []
    # The overview runs a little faster; the focused GIFs keep a slower pace.
    overview = [dict(scene, seconds=scene["seconds"] * 0.85) for scene in scenes]
    result.append(render("bytetalk-demo.gif", overview, "VISÃO GERAL"))
    realtime = [dict(scene, seconds=scene["seconds"] * 1.15) for scene in scenes
                if scene["section"] in {"conversas", "tempo-real", "leitura"}]
    result.append(render("bytetalk-tempo-real.gif", realtime, "CONVERSAS EM TEMPO REAL"))
    groups = [dict(scene, seconds=scene["seconds"] * 1.15) for scene in scenes
              if scene["section"] in {"grupos", "membros", "grupo-ao-vivo"}]
    result.append(render("bytetalk-grupos.gif", groups, "GRUPOS & ADMINISTRAÇÃO"))
    # Contact sheet for visual review. Intermediate files are intentionally not committed.
    reviewed = [s for s in SECTIONS if any(scene["section"] == s for scene in scenes)]
    review = Image.new("RGB", (1280, 500 * ((len(reviewed) + 1) // 2)), "#070b12")
    for i, section in enumerate(reviewed):
        scene = [s for s in scenes if s["section"] == section][-1]
        frame = compose(scene, "REVISÃO", 1, scene["pointer"],
                        STATIC_RING if scene["pointer"] and scene["pointer"]["clicked"] else None)
        review.paste(frame.resize((640, 500)), ((i % 2)*640, (i//2)*500))
    review.save(CAPTURE / "review.jpg", quality=95)
    (CAPTURE / "render-validation.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
