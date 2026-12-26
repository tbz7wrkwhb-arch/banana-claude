#!/usr/bin/env python3
"""Bar Hutch Visualization -- Gemini Image Generation

Generates 3 concept renders of a custom freestanding bar hutch via the
Google AI Studio (Gemini) image generation API:

  1. front    -- full front elevation, straight-on
  2. situ     -- 3/4 angle view in situ against a plaster wall
  3. detail   -- close-up of the countertop/ledger-cleat detail over the fridge

Uses only Python stdlib (urllib.request) -- no pip dependencies.

Setup:
    1. Get a free API key at https://aistudio.google.com/apikey
    2. export GEMINI_API_KEY="your-key-here"
    3. python3 render_hutch.py

Usage:
    render_hutch.py [--views front,situ,detail] [--model MODEL]
                     [--resolution 1K|2K|4K] [--api-key KEY] [--output-dir DIR]
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

DEFAULT_MODEL = "gemini-3.1-flash-image-preview"
DEFAULT_RESOLUTION = "2K"  # Must be uppercase -- lowercase values are silently rejected by the API
OUTPUT_DIR = Path(__file__).parent / "renders"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
VALID_RESOLUTIONS = {"1K", "2K", "4K"}

# Design bible: walnut, brushed brass, matte black iron, bouclé, buttery
# leather, terracotta (accent), warm plaster (background), rattan/cane.
DESIGN_BIBLE = (
    "a rich walnut veneer case with visible straight grain, brushed brass "
    "cup pulls and hardware, matte black iron accents on the trash-drawer "
    "slides and shelf brackets, a warm plaster wall behind it, woven "
    "rattan cane-mesh inset panels in the upper cabinet doors, a single "
    "terracotta ceramic vase or vessel as a color accent on the countertop, "
    "and a buttery leather-wrapped pull or bouclé-upholstered stool nearby "
    "for tactile contrast"
)

STRUCTURE = (
    "The piece is a freestanding bar hutch, 46 inches wide, 22 inches deep, "
    "80 inches tall overall, standing on its own with NO wall attachment or "
    "anchoring brackets visible (it is designed to be rental-safe). The "
    "34.5-inch-tall base is one plywood carcass split into two cavities by a "
    "3/4-inch plywood center divider: on one side, a 24-inch-wide open-backed "
    "cavity houses a stainless-and-glass-front built-in beverage fridge; on "
    "the other, a roughly 20-inch-wide closed cabinet box conceals a "
    "pull-out trash drawer on metal slides, flush with a matching walnut "
    "front panel. A 1.5-inch-thick walnut countertop spans the full width, "
    "resting on ledger cleats fixed to the side panels and center divider, "
    "bridging OVER the fridge cavity without touching the fridge itself -- a "
    "thin clearance gap is visible between the countertop underside and the "
    "fridge top. The upper hutch section STANDS DIRECTLY ON the countertop, "
    "like a traditional one-piece china hutch: its two full-height walnut "
    "side panels and solid walnut back panel run unbroken from the "
    "countertop surface up to the top, so base and upper read as a single "
    "connected tower and walnut, not wall, is visible behind every shelf. "
    "The upper is 44 inches tall (taller than the base), the same 46-inch "
    "width, and only 12 inches deep, set back 10 inches from the base's "
    "front face, creating a stepped silhouette with a usable ledge of "
    "countertop in front. Its lowest bay is an open serving niche sitting "
    "on the countertop; above that are open shelves and "
    "glass-and-cane-mesh cabinet doors for glassware display."
)

PRESTIGE_ANCHOR = "an Architectural Digest interior feature photograph"

PROMPTS = {
    "front": (
        f"A clean, straight-on front elevation photograph of a custom-built "
        f"bar hutch cabinet, centered in frame against a smooth warm plaster "
        f"wall. {STRUCTURE} The cabinet is finished with {DESIGN_BIBLE}. "
        f"Even, soft studio lighting from the front reveals the wood grain, "
        f"brass hardware sheen, and cane-mesh texture with crisp, true-to-scale "
        f"proportions as if for a furniture catalog or shop drawing reference. "
        f"Shot on a Hasselblad medium-format camera with a tack-sharp, "
        f"architectural, distortion-free perspective. {PRESTIGE_ANCHOR}, "
        f"furniture-catalog composition, no people in frame."
    ),
    "situ": (
        f"A three-quarter angle interior photograph of an open-plan living "
        f"and dining room with warm plaster walls, showing a custom bar "
        f"hutch cabinet standing against the wall beside a kitchen doorway. "
        f"{STRUCTURE} The cabinet is finished with {DESIGN_BIBLE}. Late "
        f"afternoon light rakes across the room from a nearby window, "
        f"casting soft warm shadows and highlighting the walnut grain and "
        f"brushed brass pulls; a hint of the open kitchen and dining table "
        f"is visible at the edges of frame for spatial context. Shot on a "
        f"Sony A7R IV with a 24mm lens, natural light, shallow depth of "
        f"field keeping the hutch in sharp focus. {PRESTIGE_ANCHOR}, "
        f"three-quarter hero angle, no people in frame."
    ),
    "detail": (
        f"An extreme close-up macro photograph of a walnut countertop's "
        f"front-left corner where it overhangs a built-in stainless beverage "
        f"fridge. The 1.5-inch-thick walnut countertop rests on a slim "
        f"horizontal walnut ledger cleat with a brushed brass cap, screwed to "
        f"the inner face of the cabinet's walnut side panel. The cleat and all "
        f"brass belong to the cabinet; the fridge door is plain stainless "
        f"steel, separated from the side panel by a narrow shadow gap. A "
        f"thin, deliberate clearance gap is visible between the underside of "
        f"the countertop and the top edge of the stainless-and-glass fridge "
        f"door below it, MUST clearly show the countertop is NOT resting on "
        f"the fridge. Warm directional light from camera-left rakes across "
        f"the wood grain and brass joinery, emphasizing the crisp reveal "
        f"line and construction detail. Shot on a macro lens at f/4 for "
        f"a shallow, buttery depth of field. {PRESTIGE_ANCHOR}, "
        f"woodworking construction-detail photography, no people in frame."
    ),
}


def generate_image(prompt, model, resolution, api_key):
    url = f"{API_BASE}/{model}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {
                "aspectRatio": "4:3",
                "imageSize": resolution,
            },
        },
    }
    data = json.dumps(body).encode("utf-8")

    max_retries = 3
    result = None
    for attempt in range(max_retries):
        req = urllib.request.Request(
            url, data=data, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8") if e.fp else ""
            if e.code == 429 and attempt < max_retries - 1:
                wait = 2 ** (attempt + 1)
                print(f"  rate limited, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            if e.code == 400 and "FAILED_PRECONDITION" in error_body:
                raise RuntimeError(
                    "Billing not enabled on this API key. Enable billing at "
                    "https://aistudio.google.com/apikey"
                )
            raise RuntimeError(f"HTTP {e.code}: {error_body}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Network error: {e.reason}")

    if result is None:
        raise RuntimeError("Max retries exceeded (rate limited)")

    candidates = result.get("candidates", [])
    if not candidates:
        reason = result.get("promptFeedback", {}).get("blockReason", "UNKNOWN")
        raise RuntimeError(f"No candidates returned. Reason: {reason}")

    parts = candidates[0].get("content", {}).get("parts", [])
    for part in parts:
        if "inlineData" in part:
            return base64.b64decode(part["inlineData"]["data"])

    finish_reason = candidates[0].get("finishReason", "UNKNOWN")
    raise RuntimeError(f"No image in response. finishReason: {finish_reason}")


def main():
    parser = argparse.ArgumentParser(description="Generate bar hutch concept renders via Gemini")
    parser.add_argument(
        "--views", default="front,situ,detail",
        help="Comma-separated subset of: front,situ,detail (default: all three)",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--resolution", default=DEFAULT_RESOLUTION, choices=sorted(VALID_RESOLUTIONS))
    parser.add_argument("--api-key", default=None, help="Gemini API key (or set GEMINI_API_KEY env)")
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR), help="Directory to save renders")
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_AI_API_KEY")
    if not api_key:
        print(
            "No API key found.\n\n"
            "Get a free key at https://aistudio.google.com then set it:\n"
            "    export GEMINI_API_KEY=\"your-key-here\"\n\n"
            "Or pass it directly:\n"
            "    python3 render_hutch.py --api-key YOUR_KEY",
            file=sys.stderr,
        )
        sys.exit(1)

    views = [v.strip() for v in args.views.split(",") if v.strip()]
    unknown = [v for v in views if v not in PROMPTS]
    if unknown:
        print(f"Unknown view(s): {unknown}. Valid views: {sorted(PROMPTS)}", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    saved_paths = []
    for view in views:
        print(f"Generating '{view}' view with {args.model} ({args.resolution})...")
        try:
            image_bytes = generate_image(PROMPTS[view], args.model, args.resolution, api_key)
        except RuntimeError as e:
            print(f"  FAILED: {e}", file=sys.stderr)
            continue

        # Newer models return JPEG, older ones PNG
        ext = "jpg" if image_bytes.startswith(b"\xff\xd8") else "png"
        filename = f"bar_hutch_{view}_{timestamp}.{ext}"
        output_path = (output_dir / filename).resolve()
        with open(output_path, "wb") as f:
            f.write(image_bytes)

        print(f"  saved -> {output_path}")
        saved_paths.append(output_path)

    if not saved_paths:
        print("\nNo images were generated. See errors above.", file=sys.stderr)
        sys.exit(1)

    print(f"\nDone. {len(saved_paths)}/{len(views)} render(s) saved:")
    for p in saved_paths:
        print(f"  {p}")


if __name__ == "__main__":
    main()
