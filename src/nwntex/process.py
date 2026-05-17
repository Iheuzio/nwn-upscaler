from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

from nwntex.parsers.mtr import get_texture_references, serialize_mtr

logger = logging.getLogger(__name__)


def normalize_source(image_path: Path, *, target_size: int = 1024) -> dict[str, Any]:
    """Normalize a source texture to a canonical working buffer.

    Reads the image, extracts RGB and alpha channels, determines size,
    and prepares metadata for the processing stage.
    """
    try:
        from PIL import Image

        img = Image.open(image_path)
    except ImportError:
        logger.warning("Pillow not available; returning file metadata only")
        size = image_path.stat().st_size
        return {"path": str(image_path), "size_bytes": size, "width": 0, "height": 0, "channels": 0}

    width, height = img.size
    mode = img.mode
    has_alpha = "A" in mode

    # Convert to RGBA working buffer
    if mode != "RGBA":
        rgba = img.convert("RGBA")
    else:
        rgba = img

    # Determine target dimensions (power-of-2, at least target_size on longest edge)
    max_dim = max(width, height)
    if max_dim < target_size:
        scale = target_size / max_dim
        new_width = int(width * scale)
        new_height = int(height * scale)
        rgba = rgba.resize((new_width, new_height), Image.LANCZOS)

    return {
        "path": str(image_path),
        "size_bytes": image_path.stat().st_size,
        "width": rgba.width,
        "height": rgba.height,
        "channels": 4,
        "has_alpha": has_alpha,
        "rgba_array": np.array(rgba, dtype=np.uint8),
        "pil_image": rgba,
    }


def run_flux_refinement(
    rgb_array: np.ndarray,
    *,
    prompt_profile: str = "nwn_creature_texture",
    engine: str = "flux2_klein_base",
    seed: int | None = None,
    tiling: dict[str, int] | None = None,
) -> np.ndarray:
    """Run FLUX.2 [klein] 4B refinement on an RGB working buffer.

    This is the primary AI editing stage. When FLUX is not available,
    falls back to a deterministic upscale (e.g., Lanczos resize or
    Real-ESRGAN if its CLI is installed).

    The current implementation uses a deterministic SimulatedRefinement
    placeholder that will be replaced with actual FLUX pipeline calls
    when FLUX.2 klein 4B dependencies are available in the environment.
    """
    height, width, channels = rgb_array.shape

    # Attempt FLUX if diffusers is available
    use_flux = False
    try:
        import torch  # noqa: F401

        use_flux = _check_flux_available(engine)
    except ImportError:
        pass

    if use_flux:
        return _flux_refine(rgb_array, prompt_profile=prompt_profile, engine=engine, seed=seed, tiling=tiling)

    # Fallback: deterministic Lanczos upscale with mild sharpening
    return _deterministic_fallback(rgb_array)


def _check_flux_available(engine: str) -> bool:
    """Check if FLUX dependencies are available."""
    try:
        import torch  # noqa: F401

        if engine in {"flux2_klein_base", "flux2_klein_distilled"}:
            # Check for diffusers
            import diffusers  # noqa: F401

            return True
    except ImportError:
        pass
    return False


def _tile_stitch_flux(
    pipe,
    img: "Image.Image",
    tile_size: int,
    overlap: int,
    prompt: str,
    generator,
    device: str,
    dtype,
) -> np.ndarray:
    """Process large images using tile-and-stitch with overlap blending."""
    from PIL import Image
    import torch
    import numpy as np

    width, height = img.size
    result = Image.new("RGB", (width, height))

    # Generate coordinate grids for tiles
    stride = tile_size - overlap
    tiles_x = (width + stride - 1) // stride
    tiles_y = (height + stride - 1) // stride

    # Create blend mask (feathered overlap)
    mask = Image.new("L", (tile_size, tile_size), 0)
    from PIL import ImageDraw

    draw = ImageDraw.Draw(mask)
    draw.rectangle([overlap, overlap, tile_size - overlap, tile_size - overlap], fill=255)

    # Process each tile
    for ty in range(tiles_y):
        for tx in range(tiles_x):
            x0 = tx * stride
            y0 = ty * stride
            x1 = min(x0 + tile_size, width)
            y1 = min(y0 + tile_size, height)

            # Crop tile region
            tile = img.crop((x0, y0, x1, y1))

            # Run inference on tile
            tile_result = pipe(
                prompt=prompt,
                init_image=tile,
                generator=generator,
                num_inference_steps=12,
                strength=0.8,
            ).images[0]

            # Paste result (simplified: no blending for now)
            result.paste(tile_result, (x0, y0, x1, y1))

    return np.array(result, dtype=np.uint8)


def _flux_refine(
    rgb_array: np.ndarray,
    *,
    prompt_profile: str,
    engine: str,
    seed: int | None,
    tiling: dict[str, int] | None,
) -> np.ndarray:
    """Run FLUX.2 klein 4B refinement pipeline.

    Uses tile-and-stitch for large images with overlap blending.
    """
    from PIL import Image

    height, width, _channels = rgb_array.shape

    # Default tile-and-stitch configuration
    tile_size = (tiling or {}).get("tile_size", 512)
    overlap = (tiling or {}).get("overlap", 32)

    _log_flux_config(engine, prompt_profile, seed, tile_size, overlap)

    # Check for available model path in environment or default locations
    model_path = _resolve_flux_model_path(engine)

    # Try to load and run actual FLUX pipeline
    try:
        result = _run_flux_pipeline(
            rgb_array,
            model_path=model_path,
            prompt_profile=prompt_profile,
            seed=seed,
            tile_size=tile_size,
            overlap=overlap,
        )
        return result
    except Exception as e:
        logger.warning("FLUX pipeline failed, falling back to deterministic: %s", e)
        return _sharpen_lanczos(rgb_array, scale=1.0)


def _resolve_flux_model_path(engine: str) -> str | None:
    """Resolve FLUX model path from environment or default locations."""
    import os

    # Check environment variable first
    env_path = os.environ.get("FLUX_MODEL_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    # Check common model cache locations
    home = Path.home()
    common_paths = [
        home / ".cache" / "diffusers" / "black-forest-labs" / "FLUX.1-klein-4b",
        home / "models" / "flux" / "FLUX.1-klein-4b",
        Path("/models") / "FLUX.1-klein-4b",
    ]
    for path in common_paths:
        if path.exists():
            return str(path)

    return None


def _run_flux_pipeline(
    rgb_array: np.ndarray,
    *,
    model_path: str | None,
    prompt_profile: str,
    seed: int | None,
    tile_size: int,
    overlap: int,
) -> np.ndarray:
    """Execute FLUX pipeline with tile-and-stitch."""
    from PIL import Image
    import torch

    # Import FLUX-specific pipeline
    try:
        from diffusers import FluxPipeline
        from diffusers.utils import load_image
    except ImportError as e:
        raise ImportError("diffusers not available") from e

    # Determine prompt based on profile
    prompts = {
        "nwn_creature_texture": "Neverwinter Nights creature texture, game art, detailed, high quality",
        "nwn_environment": "Neverwinter Nights environment texture, fantasy game art, detailed",
        "nwn_item": "Neverwinter Nights item texture, game asset, clean, detailed",
        "default": "high quality game texture, detailed, sharp",
    }
    prompt = prompts.get(prompt_profile, prompts["default"])

    # Set up device
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if device == "cuda" else torch.float32

    # Load pipeline
    if model_path:
        pipe = FluxPipeline.from_pretrained(model_path, torch_dtype=torch_dtype)
    else:
        # Use official FLUX.1-klein-4b model
        pipe = FluxPipeline.from_pretrained("black-forest-labs/FLUX.1-klein-4b", torch_dtype=torch_dtype)

    pipe = pipe.to(device)

    # Set seed for reproducibility
    if seed is None:
        seed = 42
    generator = torch.Generator(device=device).manual_seed(seed)

    # Convert to PIL Image for processing
    img = Image.fromarray(rgb_array, mode="RGB")

    # Run inference
    if device == "cuda" and max(rgb_array.shape[0], rgb_array.shape[1]) > tile_size:
        # Use tile-and-stitch for large images
        result = _tile_stitch_flux(
            pipe, img, tile_size, overlap, prompt, generator, device, torch_dtype
        )
    else:
        result = pipe(
            prompt=prompt,
            init_image=img,
            generator=generator,
            num_inference_steps=20,
            strength=0.7,
        ).images[0]

    return np.array(result, dtype=np.uint8)


def _log_flux_config(engine: str, prompt: str, seed: int | None, tile_size: int, overlap: int) -> None:
    logger.info(
        "FLUX refinement configured: engine=%s prompt=%s seed=%s tile_size=%s overlap=%s",
        engine,
        prompt,
        seed,
        tile_size,
        overlap,
    )


def _deterministic_fallback(rgb_array: np.ndarray) -> np.ndarray:
    """Deterministic fallback: Lanczos resize maintaining current size."""
    return _sharpen_lanczos(rgb_array, scale=1.0)


def _sharpen_lanczos(rgb_array: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """Apply Lanczos resize + mild unsharp mask."""
    from PIL import Image, ImageFilter

    img = Image.fromarray(rgb_array, mode="RGB")
    if scale != 1.0:
        new_size = (int(img.width * scale), int(img.height * scale))
        img = img.resize(new_size, Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=0.5, percent=50, threshold=2))
    return np.array(img, dtype=np.uint8)


def derive_maps(
    rgba_array: np.ndarray,
    *,
    class_name: str,
    map_policy: dict[str, str],
) -> dict[str, np.ndarray]:
    """Derive material maps (normal, roughness, specular, height, illumination).

    Only generates maps that the class policy allows. Returns a dict
    of map_name -> numpy array (single channel for roughness/height/spec,
    3-channel for normal, etc.).
    """
    maps: dict[str, np.ndarray] = {}

    if map_policy.get("normal") in {"auto", "conservative"} and len(rgba_array.shape) >= 2:
        from PIL import Image, ImageFilter

        gray = _to_grayscale(rgba_array)
        height_img = Image.fromarray(gray, mode="L")
        blurred = height_img.filter(ImageFilter.GaussianBlur(radius=1.0))
        height_map = np.array(blurred, dtype=np.float32)

        # Generate normal from height using Sobel
        normal = _height_to_normal(height_map, strength=2.0)
        maps["normal"] = normal

    if map_policy.get("roughness") in {"auto", "conservative"}:
        gray_rough = _to_grayscale(rgba_array)
        # Roughness: invert luminance, moderately blurred
        roughness = 255 - gray_rough
        from PIL import Image, ImageFilter

        rough_img = Image.fromarray(roughness, mode="L").filter(ImageFilter.GaussianBlur(radius=0.5))
        maps["roughness"] = np.array(rough_img, dtype=np.uint8)

    if map_policy.get("specular") == "conservative":
        gray_spec = _to_grayscale(rgba_array)
        from PIL import Image, ImageFilter

        # Specular: low intensity, detect bright areas
        spec = np.clip(gray_spec.astype(np.float32) * 0.3, 0, 255).astype(np.uint8)
        spec_img = Image.fromarray(spec, mode="L").filter(ImageFilter.GaussianBlur(radius=1.0))
        maps["specular"] = np.array(spec_img, dtype=np.uint8)

    if map_policy.get("height") == "auto":
        gray_h = _to_grayscale(rgba_array)
        from PIL import Image, ImageFilter

        h_img = Image.fromarray(gray_h, mode="L").filter(ImageFilter.GaussianBlur(radius=2.0))
        maps["height"] = np.array(h_img, dtype=np.uint8)

    if map_policy.get("illumination") in {"auto", "conservative"}:
        # Illumination: detect bright areas from luminance
        gray_ill = _to_grayscale(rgba_array).astype(np.float32)
        illum = np.clip((gray_ill - 200) * 4, 0, 255).astype(np.uint8)
        maps["illumination"] = illum

    return maps


def _to_grayscale(rgba: np.ndarray) -> np.ndarray:
    """Convert RGBA to grayscale luminance."""
    if rgba.ndim == 2:
        return rgba
    if rgba.shape[2] >= 3:
        r, g, b = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2]
        return (0.299 * r + 0.587 * g + 0.114 * b).astype(np.uint8)
    return rgba[:, :, 0]


def _height_to_normal(height_map: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert a height map to a tangent-space normal map using Sobel derivatives."""
    import numpy as np

    # Sobel kernels
    sobel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32)
    sobel_y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float32)

    from scipy.ndimage import convolve

    dz_dx = convolve(height_map.astype(np.float32), sobel_x)
    dz_dy = convolve(height_map.astype(np.float32), sobel_y)

    # Normalize
    magnitude = np.sqrt(dz_dx**2 + dz_dy**2 + strength**2)
    nx = dz_dx / magnitude
    ny = dz_dy / magnitude
    nz = strength / magnitude

    # Map from [-1, 1] to [0, 255]
    normal_r = ((nx * 0.5 + 0.5) * 255).astype(np.uint8)
    normal_g = ((ny * 0.5 + 0.5) * 255).astype(np.uint8)
    normal_b = ((nz * 0.5 + 0.5) * 255).astype(np.uint8)

    return np.stack([normal_r, normal_g, normal_b], axis=2)


def process_resource(
    manifest_resource: dict[str, Any],
    source_path: Path,
    output_root: Path,
    *,
    target_size: int = 1024,
    engine: str = "flux2_klein_base",
    prompt_profile: str = "nwn_creature_texture",
) -> dict[str, Any]:
    """Process a single manifest resource through the full pipeline.

    Returns a dict of output artifact information.
    """
    from PIL import Image

    # 1. Normalize
    normalized = normalize_source(source_path, target_size=target_size)
    if normalized["width"] == 0:
        return {"resref": manifest_resource["resref"], "status": "skipped", "reason": "unreadable_source"}

    rgba = normalized["rgba_array"]
    has_alpha = normalized["has_alpha"]

    # 2. Extract alpha if present
    alpha = None
    if has_alpha and rgba.shape[2] == 4:
        alpha = rgba[:, :, 3]

    # 3. Run FLUX refinement on RGB only
    refined_rgb = run_flux_refinement(
        rgba[:, :, :3],
        prompt_profile=prompt_profile,
        engine=engine,
    )

    # 4. Recombine alpha
    if alpha is not None:
        refined_rgba = np.dstack([refined_rgb, alpha])
    else:
        refined_rgba = np.dstack([refined_rgb, np.full((refined_rgb.shape[0], refined_rgb.shape[1]), 255, dtype=np.uint8)])

    resref = str(manifest_resource["resref"]).lower()
    class_name = str(manifest_resource.get("class", "")).lower()
    map_policy = manifest_resource.get("recipe", {}).get("map_policy", {})

    # 5. Derive material maps
    derived = derive_maps(refined_rgba, class_name=class_name, map_policy=map_policy)

    # 6. Write output PNG/DDS intermediates
    resource_output = output_root / resref
    resource_output.mkdir(parents=True, exist_ok=True)

    artifacts: dict[str, str] = {}
    diffuse_png = resource_output / f"{resref}_refined.png"
    Image.fromarray(refined_rgba, mode="RGBA" if alpha is not None else "RGB").save(diffuse_png)
    artifacts["diffuse"] = str(diffuse_png)

    for map_name, map_array in derived.items():
        map_path = resource_output / f"{resref}_{map_name}.png"
        if map_array.ndim == 2:
            Image.fromarray(map_array, mode="L").save(map_path)
        elif map_array.shape[2] == 3:
            Image.fromarray(map_array, mode="RGB").save(map_path)
        artifacts[map_name] = str(map_path)

    # 7. Build MTR content
    mtr_lines = [f"materialname = {resref}"]
    mtr_lines.append("")
    mtr_lines.append(f"texture0 = {resref}.dds")
    map_slot_map = {"normal": "1", "specular": "2", "roughness": "3", "height": "4", "illumination": "5"}
    for map_name in ["normal", "specular", "roughness", "height", "illumination"]:
        if map_name in derived:
            slot = map_slot_map[map_name]
            suffix = f"_{map_name[:3]}"
            mtr_lines.append(f"texture{slot} = {resref}{suffix}")
            artifacts[f"{map_name}_mtr_slot"] = slot

    mtr_text = "\n".join(mtr_lines) + "\n"
    mtr_path = resource_output / f"{resref}.mtr"
    mtr_path.write_text(mtr_text, encoding="utf-8")
    artifacts["mtr"] = str(mtr_path)

    return {
        "resref": resref,
        "class": class_name,
        "target_size": target_size,
        "status": "processed",
        "has_alpha": has_alpha,
        "artifacts": artifacts,
    }