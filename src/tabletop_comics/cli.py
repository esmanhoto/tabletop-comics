import argparse
import os
import sys
from pathlib import Path

import requests

from .comfy import ComfyError
from .generate import contact_sheet, generate, review_pdf
from .page import render_pages
from .scene import SpecError, load_scene

DEFAULT_COMFY = "http://127.0.0.1:8188"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tabletop-comics", description="Turn tabletop RPG scenes into comic pages.")
    commands = parser.add_subparsers(dest="command", required=True)

    gen = commands.add_parser("generate", help="generate candidate images for a scene's panels")
    gen.add_argument("scene", type=Path, help="scene YAML file inside a campaign folder (one with cast.yaml)")
    gen.add_argument("--panel", action="append", dest="panels", help="only this panel id (repeatable)")
    gen.add_argument("--count", type=int, help="new candidates per panel (default: the scene's 'candidates')")
    gen.add_argument("--comfy", default=os.environ.get("COMFY_URL", DEFAULT_COMFY), help=f"ComfyUI URL (default: $COMFY_URL or {DEFAULT_COMFY})")
    gen.add_argument("--dry-run", action="store_true", help="print the prompts without generating")
    gen.add_argument("--draft", action="store_true",
                     help="quick drafts without reference images, at half size and steps, into the panel's drafts/ folder")
    gen.add_argument("--from", type=Path, dest="base", metavar="DRAFT",
                     help="finish one panel at full quality, starting from an approved draft so its layout carries over")
    gen.add_argument("--strength", type=float, default=0.75,
                     help="with --from, how much of the draft gets redrawn, from 0 to 1 (default 0.75); lower keeps more of it")

    page = commands.add_parser("page", help="lay out and letter comic pages")
    page.add_argument("pages", type=Path, nargs="+", help="page YAML files")
    page.add_argument("--out", type=Path, help="folder for the PNGs (default: next to each YAML)")
    page.add_argument("--pdf", type=Path, help="also write all pages into this PDF")

    review = commands.add_parser("review", help="put every candidate of some scenes into one PDF to pick from")
    review.add_argument("scenes", type=Path, nargs="+", help="scene YAML files")
    review.add_argument("--out", type=Path, required=True, help="PDF to write, one page per panel")

    contact = commands.add_parser("contact", help="rebuild the contact sheet of a candidates folder")
    contact.add_argument("folder", type=Path)

    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            generate(load_scene(args.scene), args.panels, args.count, args.comfy, args.dry_run,
                     draft=args.draft, base=args.base, strength=args.strength)
        elif args.command == "page":
            for path in render_pages(args.pages, args.out, args.pdf):
                print(path)
        elif args.command == "review":
            print(review_pdf([load_scene(path) for path in args.scenes], args.out))
        elif args.command == "contact":
            print(contact_sheet(args.folder))
    except (SpecError, ComfyError) as error:
        sys.exit(f"error: {error}")
    except requests.ConnectionError:
        sys.exit(f"error: cannot reach ComfyUI at {args.comfy}; is it running?")


if __name__ == "__main__":
    main()
