#!/usr/bin/env python3
"""Compose real browser screenshots into captioned, looping portfolio GIFs."""
import json
import os
from pathlib import Path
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


def compose(scene, series, progress, pointer=None, pulse=False):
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
    shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (37, 173, 1243, 933), radius=16, fill=(0, 0, 0, 120))
    image = Image.alpha_composite(image.convert("RGBA"),
                                  shadow.filter(ImageFilter.GaussianBlur(9))).convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((39, 167, 1241, 925), radius=12,
                           fill="#1b2433", outline="#364257", width=1)
    for x, color in [(59, "#fb7771"), (79, "#f2c765"), (99, "#62d79b")]:
        draw.ellipse((x, 181, x+9, 190), fill=color)
    draw.rounded_rectangle((350, 175, 930, 197), radius=5, fill="#111a27")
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
        draw = ImageDraw.Draw(image)
        draw.rectangle((639, 204, 640, 923), fill="#0b111b")

    if pointer:
        x, y = 40 + pointer["x"], 204 + pointer["y"]
        if pulse:
            overlay = Image.new("RGBA", SIZE, (0, 0, 0, 0))
            ring = ImageDraw.Draw(overlay)
            ring.ellipse((x-24, y-24, x+24, y+24), fill=(52, 211, 153, 45),
                         outline=(52, 211, 153, 220), width=3)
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


def render(name, scenes, series):
    # Keep screenshot durations; a few intermediate cursor positions clarify the actions.
    frames, durations = [], []
    previous_scene = None
    previous_pointer = None
    section_elapsed = 0
    total_by_section = {}
    for scene in scenes:
        total_by_section[scene["section"]] = (
            total_by_section.get(scene["section"], 0) + scene["seconds"])
    for scene in scenes:
        changed = previous_scene and (
            previous_scene["section"] != scene["section"] or
            len(previous_scene["images"]) != len(scene["images"]))
        if previous_scene and previous_scene["section"] != scene["section"]:
            section_elapsed = 0
        section_elapsed += scene["seconds"]
        progress = section_elapsed / total_by_section[scene["section"]]
        frame = compose(scene, series, progress, scene["pointer"],
                        bool(scene["pointer"] and scene["pointer"]["clicked"]))
        glide = (not changed and previous_pointer and scene["pointer"]
                 and scene["seconds"] >= 0.6)
        if changed:
            source = frames[-1]
            for alpha in (0.25, 0.5, 0.75):
                frames.append(Image.blend(source, frame, alpha))
                durations.append(70)
        elif glide:
            for step in range(1, 5):
                t = step / 5
                ease = t*t*(3-2*t)
                cursor = {key: previous_pointer[key] +
                          (scene["pointer"][key]-previous_pointer[key])*ease
                          for key in ("x", "y")}
                frames.append(compose(previous_scene, series, progress, cursor))
                durations.append(60)
        frames.append(frame)
        durations.append(max(100, round(scene["seconds"]*1000) - (240 if glide else 0)))
        previous_scene, previous_pointer = scene, scene["pointer"]

    # One shared palette avoids flicker between keyframes; no dithering keeps text clean.
    samples = Image.new("RGB", (320*4, 250*((len(frames)+3)//4)))
    for i, frame in enumerate(frames):
        samples.paste(frame.resize((320, 250)), ((i % 4)*320, (i//4)*250))
    base_palette = samples.quantize(colors=231, method=Image.Quantize.MEDIANCUT)
    # Large neutral regions must not crowd out small emerald, blue, red or amber
    # details (read receipts, presence badges, toasts). Reserve entries for them.
    accents = []
    for count, color in samples.getcolors(samples.width*samples.height):
        if max(color)-min(color) > 60:
            accents.extend([color] * min(count, 1000))
    accent_sample = Image.new("RGB", (max(1, len(accents)), 1))
    if accents:
        accent_sample.putdata(accents)
    accent_palette = accent_sample.quantize(colors=24)
    palette = Image.new("P", (1, 1))
    palette.putpalette(base_palette.getpalette()[:231*3] +
                       accent_palette.getpalette()[:24*3] + [0, 0, 0])
    converted = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    target = DEST / name
    converted[0].save(target, save_all=True, append_images=converted[1:],
                      duration=durations, loop=0, optimize=True, disposal=1)
    optimized = CAPTURE / name
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i",
                    str(target), "-filter_complex",
                    "[0:v]split[a][b];[a]palettegen=max_colors=256[p];"
                    "[b][p]paletteuse=dither=none",
                    "-c:v", "gif", "-gifflags", "+transdiff",
                    "-fps_mode", "passthrough", "-loop", "0", str(optimized)], check=True)
    if optimized.stat().st_size < target.stat().st_size:
        target.write_bytes(optimized.read_bytes())
    with Image.open(target) as gif:
        actual_duration = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            actual_duration += gif.info.get("duration", 0)
        assert gif.info.get("loop") == 0
        assert gif.size == SIZE and gif.n_frames > 1
    assert target.stat().st_size < 10*1024*1024, f"{target.name} exceeds 10 MiB."
    print(f"{name}: {actual_duration/1000:.2f}s, "
          f"{target.stat().st_size/1024/1024:.2f} MiB")
    return {"file": name, "duration_seconds": actual_duration/1000,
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
        frame = compose(scene, "REVISÃO", 1, scene["pointer"])
        review.paste(frame.resize((640, 500)), ((i % 2)*640, (i//2)*500))
    review.save(CAPTURE / "review.jpg", quality=95)
    (CAPTURE / "render-validation.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
