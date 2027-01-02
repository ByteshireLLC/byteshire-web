#!/usr/bin/env python3
"""Import one app's listing copy, What's New history and art into this repo.

Usage: scripts/import-app.py <slug> [--source-root <folder>]

The app repos are looked for beside this one, or in the folder given.

Reads the app's MARKETING.md, its raw app captures and art (locations in
scripts/app-sources.json) and writes:

    src/content/listings/<slug>.json   subtitle, promotional text, description blocks
    src/content/releases/<slug>.json   shipped App Store versions and their What's New
    src/assets/apps/<slug>/            icon, link-preview image, captures/, large/, press/, props/
    src/assets/frames/                 Apple device bezels, from Koubou's frame cache
    public/fonts/<slug>/               the app's brand typeface and its license

The captures are the app's own screenshots before Koubou frames and captions
them for the App Store; the landing page shows them in Apple's bezels instead
(SPEC › Principles › "A landing page does what the App Store can't").

Everything it writes is generated: change the source in the app's repo and run
this again, never edit the output by hand (SPEC › Principles). It runs on the
user's Mac, where the sibling repos live; the deploy only reads its output.

A What's New block counts as shipped when its MARKETING.md heading says so, as in
"(shipped)" or "(iOS, shipped)", or when its version is the one Apple's lookup
endpoint says is live now. Release dates and versions from earlier imports are
kept, because neither source gives them again.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent


def fail(message):
    print(f"FATAL: {message}", file=sys.stderr)
    sys.exit(1)


def section(markdown, heading):
    """The text under a '## heading', up to the next '## '."""
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", markdown, re.S | re.M)
    if not match:
        fail(f"MARKETING.md has no '## {heading}' section")
    return match.group(1)


def first_fence(text, after=None):
    """The first fenced block in text, optionally after a marker line."""
    if after:
        index = text.find(after)
        if index < 0:
            fail(f"marker {after!r} not found")
        text = text[index:]
    match = re.search(r"^```\n(.*?)\n```", text, re.S | re.M)
    if not match:
        fail(f"no fenced block found{' after ' + after if after else ''}")
    return match.group(1)


def blocks(plain):
    """Plain App Store text → paragraphs and bullet lists."""
    out = []
    for chunk in re.split(r"\n\s*\n", plain.strip()):
        lines = [line.rstrip() for line in chunk.splitlines() if line.strip()]
        # A short first line with no closing punctuation is a section heading when
        # more text follows it ("Repeat", "Also in 2.1.1"), or when it stands alone
        # in capitals ("TAKE THE TOUR").
        # A list that opens with a short bullet is still a list.
        short = len(lines[0]) <= 48 and not re.search(r"^• |[.!?:,]$", lines[0])
        if short and (len(lines) > 1 or lines[0].isupper()):
            out.append({"type": "h", "text": lines.pop(0)})
        paragraph, items = [], []
        for line in lines:
            if line.startswith("• "):
                if paragraph:
                    out.append({"type": "p", "text": " ".join(paragraph)})
                    paragraph = []
                items.append(line[2:].strip())
            else:
                if items:
                    out.append({"type": "ul", "items": items})
                    items = []
                paragraph.append(line)
        if paragraph:
            # A short line followed by more text is a heading ("Repeat", "Also in 2.1.1").
            out.append({"type": "p", "text": " ".join(paragraph)})
        if items:
            out.append({"type": "ul", "items": items})
    return out


def live_version(app_store_id):
    url = f"https://itunes.apple.com/lookup?id={app_store_id}"
    with urllib.request.urlopen(url, timeout=20) as response:
        if response.status != 200:
            fail(f"lookup returned HTTP {response.status} for {url}")
        results = json.load(response).get("results", [])
    if not results:
        fail(f"lookup found no app with id {app_store_id}")
    return results[0]


def releases(markdown, live, earlier=()):
    """The versions the public has had, newest first, one entry each.

    `earlier` is the last import's list. Apple's lookup gives only the live
    version's date, and an app's first version has no notes in MARKETING.md, so
    dates and versions known from earlier imports are carried over.
    """
    # A first version has no What's New: App Store Connect doesn't offer the field.
    text = section(markdown, "What's New") if "\n## What's New\n" in markdown else ""
    headings = list(re.finditer(r"^\*\*(?:Draft|Previous)[^v*]*v([\d.]+)[^*]*\*\*", text, re.M))
    found, mac_notes = {}, set()
    for index, heading in enumerate(headings):
        label, version = heading.group(0), heading.group(1)
        if not re.search(r"(?<!not )\bshipped\b", label) and version != live["version"]:
            continue
        # A version whose Mac notes differ has a block for each. The page shows
        # one entry per version, with the iPhone and iPad text.
        mac_only = "Mac" in label and "iOS" not in label
        if version in found and (mac_only or version not in mac_notes):
            continue
        (mac_notes.add if mac_only else mac_notes.discard)(version)
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        found[version] = {"version": version, "blocks": blocks(first_fence(text[heading.start():end]))}
    for entry in earlier:
        known = found.setdefault(entry["version"], entry)
        if "date" in entry:
            known["date"] = entry["date"]
    if live["version"] not in found:
        if found:
            fail(f"MARKETING.md has no What's New for {live['version']}, the version on the App Store")
        found[live["version"]] = {"version": live["version"], "blocks": []}
    found[live["version"]]["date"] = live["currentVersionReleaseDate"][:10]
    return sorted(found.values(), key=lambda entry: [int(n) for n in entry["version"].split(".")], reverse=True)


def longest_side(path):
    result = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True, text=True)
    sizes = [int(n) for n in re.findall(r"pixel(?:Width|Height): (\d+)", result.stdout)]
    if result.returncode != 0 or len(sizes) != 2:
        fail(f"sips could not read the size of {path}: {result.stderr.strip()}")
    return max(sizes)


def resize(source, target, longest, quality=85):
    """Shrink to at most `longest` pixels on the long side, as JPEG. Never enlarges."""
    target.parent.mkdir(parents=True, exist_ok=True)
    longest = min(longest, longest_side(source))
    result = subprocess.run(
        ["sips", "-Z", str(longest), "-s", "format", "jpeg", "-s", "formatOptions", str(quality), str(source), "--out", str(target)],
        capture_output=True, text=True,
    )
    # sips can warn and still exit 0 on a file it can't read, so check the output too.
    if result.returncode != 0 or not target.exists():
        fail(f"sips could not convert {source}: {(result.stderr or result.stdout).strip()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slug")
    parser.add_argument("--source-root", default=str(SITE.parent))
    args = parser.parse_args()

    sources = json.loads((SITE / "scripts/app-sources.json").read_text())
    config = sources.get(args.slug) or fail(f"{args.slug} is not in scripts/app-sources.json")
    root = Path(args.source_root).expanduser()
    repo, assets = root / config["repo"], root / config["assets"]
    for path in (repo / "MARKETING.md", assets):
        if not path.exists():
            fail(f"{path} not found")

    markdown = (repo / "MARKETING.md").read_text(encoding="utf-8")
    live = live_version(config["appStoreId"])

    listing = {
        "subtitle": first_fence(section(markdown, "Subtitle")),
        "promotionalText": first_fence(section(markdown, "Promotional Text")),
        "description": blocks(first_fence(section(markdown, "Description"))),
    }
    imported = SITE / "src/content/releases" / f"{args.slug}.json"
    earlier = json.loads(imported.read_text(encoding="utf-8"))["versions"] if imported.exists() else []
    release_list = {"liveVersion": live["version"], "versions": releases(markdown, live, earlier)}

    for folder, data in (("listings", listing), ("releases", release_list)):
        out = SITE / "src/content" / folder / f"{args.slug}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out.relative_to(SITE)}")

    art = SITE / "src/assets/apps" / args.slug
    if art.exists():
        shutil.rmtree(art)
    # The icon as the App Store shows it, rendered by Apple, when the app is live.
    # Icon Composer bundles hold layers, not a flat image, so this is the
    # reliable source; an app not on the store yet uses its configured file.
    icon_url = re.sub(r"512x512bb\.\w+$", "1024x1024bb.png", live.get("artworkUrl512", ""))
    press = config.get("press", {})
    if icon_url:
        downloaded = art / "icon-source.png"
        art.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(icon_url, timeout=30) as response:
            if response.status != 200:
                fail(f"icon download returned HTTP {response.status} for {icon_url}")
            downloaded.write_bytes(response.read())
        resize(downloaded, art / "icon.jpg", 512)
        if press:
            # The press page offers the same icon at its full size.
            (art / "press").mkdir(exist_ok=True)
            downloaded.rename(art / "press/icon.png")
        else:
            downloaded.unlink()
    else:
        resize(assets / config["icon"], art / "icon.jpg", 512)
    resize(assets / config["ogImage"], art / "og.jpg", 1600)
    for name, relative in config.get("captures", {}).items():
        resize(assets / relative, art / "captures" / f"{name}.jpg", 1400)
    print(f"wrote {len(config.get('captures', {}))} captures to {(art / 'captures').relative_to(SITE)}")
    # Art a page shows at or near the full width of a desktop window.
    for name, relative in config.get("large", {}).items():
        resize(assets / relative, art / "large" / f"{name}.jpg", 2400)
    print(f"wrote {len(config.get('large', {}))} large images to {(art / 'large').relative_to(SITE)}")
    # Art the press page offers for download: screenshots at their full size, and
    # anything that isn't a screenshot, such as a clip, byte for byte.
    for name, relative in press.get("screenshots", {}).items():
        resize(assets / relative, art / "press" / f"{name}.jpg", sys.maxsize, quality=92)
    for name, relative in press.get("files", {}).items():
        source = assets / relative
        if not source.exists():
            fail(f"press.files.{name}: {source} not found")
        target = art / "press" / f"{name}{source.suffix.lower()}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    if press:
        print(f"wrote {len(press.get('screenshots', {})) + len(press.get('files', {}))} press files to {(art / 'press').relative_to(SITE)}")
    for group, patterns in config.get("props", {}).items():
        if group.startswith("_"):
            continue
        files = [f for pattern in patterns for f in sorted(assets.glob(pattern))]
        if not files:
            fail(f"props.{group} matched no files")
        for index, source in enumerate(files, start=1):
            if source.suffix == ".svg":
                # Vector art keeps its own name and format.
                target = art / "props" / group / source.name.lower()
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            else:
                resize(source, art / "props" / group / f"{index:02d}.jpg", 512)
        print(f"wrote {len(files)} {group} to {(art / 'props' / group).relative_to(SITE)}")

    # Apple's product bezels, kept as PNG for the transparent screen. Shared by
    # every app, so they sit outside the app's folder.
    caches = sorted((Path.home() / ".koubou/frames").glob("*/"))
    if config.get("frames") and not caches:
        fail("no Koubou frame cache in ~/.koubou/frames — run any kou render once to download it")
    for name in config.get("frames", []):
        source = caches[-1] / f"{name}.png"
        if not source.exists():
            fail(f"frame {source} not found")
        target = SITE / "src/assets/frames" / (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".png")
        target.parent.mkdir(parents=True, exist_ok=True)
        longest = min(1600, longest_side(source))
        result = subprocess.run(["sips", "-Z", str(longest), str(source), "--out", str(target)], capture_output=True, text=True)
        if result.returncode != 0:
            fail(f"sips could not resize {source}: {result.stderr.strip()}")
    print(f"wrote {len(config.get('frames', []))} device frames to src/assets/frames")

    # A brand typeface to serve, when the app's look uses one that browsers don't have.
    if config.get("font"):
        fonts = SITE / "public/fonts" / args.slug
        fonts.mkdir(parents=True, exist_ok=True)
        for key in ("file", "license"):
            shutil.copy2(assets / config["font"][key], fonts / Path(config["font"][key]).name)
        print(f"copied {config['font']['family']} to {fonts.relative_to(SITE)}")


if __name__ == "__main__":
    main()
