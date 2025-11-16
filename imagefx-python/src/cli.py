import argparse
import os
import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.append(str(Path(__file__).parent.parent))

from src.imagefx import ImageFX, ImageFXError, Prompt

def get_cookie(args):
    """Gets cookie from args or environment variable."""
    cookie = args.cookie or os.environ.get("GOOGLE_COOKIE")
    if not cookie:
        print("Error: Google account cookie is required. Use --cookie or set GOOGLE_COOKIE environment variable.", file=sys.stderr)
        sys.exit(1)
    return cookie

def generate(args):
    """Handles the 'generate' command."""
    try:
        cookie = get_cookie(args)
        fx = ImageFX(cookie)

        prompt = Prompt(
            prompt=args.prompt,
            generation_model=args.model,
            number_of_images=args.count,
            aspect_ratio=args.size,
            seed=args.seed
        )

        print(f"[*] Generating {args.count} image(s) for prompt: '{args.prompt}'...")
        generated_images = fx.generate_image(prompt, retries=args.retry)

        save_dir = Path(args.dir)
        save_dir.mkdir(parents=True, exist_ok=True)

        for i, image in enumerate(generated_images):
            saved_path = image.save(str(save_dir))
            print(f"[+] Image {i+1}/{len(generated_images)} saved at: {saved_path}")

    except ImageFXError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(1)

def fetch(args):
    """Handles the 'fetch' command."""
    try:
        cookie = get_cookie(args)
        fx = ImageFX(cookie)

        print(f"[*] Fetching image with media ID: {args.mediaId}...")
        image = fx.get_image_from_id(args.mediaId)

        save_dir = Path(args.dir)
        saved_path = image.save(str(save_dir))
        print(f"[+] Image saved at: {saved_path}")

    except ImageFXError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(1)


def caption(args):
    """Handles the 'caption' command."""
    try:
        cookie = get_cookie(args)
        fx = ImageFX(cookie)

        print(f"[*] Generating caption(s) for image: {args.image}...")
        captions = fx.generate_captions_from_image(args.image, args.type, args.count)

        print("[+] Generated Captions:")
        for i, cap in enumerate(captions):
            print(f"  {i+1}. {cap}")

    except ImageFXError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Unofficial API for Google's ImageFX.")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Available commands")

    # Generate command
    parser_generate = subparsers.add_parser("generate", help="Generate an image from a textual description.")
    parser_generate.add_argument("-p", "--prompt", required=True, help="Textual description of the image to be generated.")
    parser_generate.add_argument("-m", "--model", default="IMAGEN_3", help="Model to be used for image generation.")
    parser_generate.add_argument("-n", "--count", type=int, default=4, help="Number of images to generate.")
    parser_generate.add_argument("--size", "--sz", dest="size", default="IMAGE_ASPECT_RATIO_SQUARE", help="Aspect ratio of the image.")
    parser_generate.add_argument("-s", "--seed", type=int, default=0, help="Seed value for image generation.")
    parser_generate.add_argument("-r", "--retry", type=int, default=0, help="Number of retries if fetch fails.")
    parser_generate.add_argument("-d", "--dir", default=".", help="Directory to save generated images.")
    parser_generate.add_argument("-c", "--cookie", help="Google account cookie.")
    parser_generate.set_defaults(func=generate)

    # Fetch command
    parser_fetch = subparsers.add_parser("fetch", help="Fetch an image using its unique media ID.")
    parser_fetch.add_argument("mediaId", help="Unique ID of the generated image.")
    parser_fetch.add_argument("-d", "--dir", default=".", help="Directory to save the image.")
    parser_fetch.add_argument("-c", "--cookie", help="Google account cookie.")
    parser_fetch.set_defaults(func=fetch)

    # Caption command
    parser_caption = subparsers.add_parser("caption", help="Generate a detailed caption from an image.")
    parser_caption.add_argument("-i", "--image", required=True, help="Path to the image to be captioned.")
    parser_caption.add_argument("-t", "--type", required=True, help="Type of the image (e.g., png, jpeg, webp).")
    parser_caption.add_argument("-n", "--count", type=int, default=1, help="Number of captions to generate.")
    parser_caption.add_argument("-c", "--cookie", help="Google account cookie.")
    parser_caption.set_defaults(func=caption)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
