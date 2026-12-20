import base64
import io
import os
import tempfile
import urllib.request
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from grabcut import grabcut_segment
from model import gradcam_overlay, load_model, one_result
from model import predict as run_model

BASE_URL = os.getenv(
    "MODEL_BASE_URL",
    "https://github.com/dsai-applied-ai-26-27/LeafShift/releases/download/onnx-latest",
).rstrip("/")
FILES = {"colour": "resnet18_colour_best.onnx", "segmented": "resnet18_segmented_best.onnx"}
MODELS = {}

app = FastAPI()


def png_b64(pil_img):
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@app.on_event("startup")
def load_models():
    folder = Path(tempfile.gettempdir()) / "leafshift-models"
    folder.mkdir(exist_ok=True)
    for variant, filename in FILES.items():
        path = folder / filename
        urllib.request.urlretrieve(f"{BASE_URL}/{filename}", path)
        MODELS[variant] = load_model(str(path))


@app.get("/api/health")
def health():
    return {"status": "ok", "models_loaded": len(MODELS) == 2}


@app.post("/api/predict")
async def predict(image: UploadFile = File(...), variant: str = Form(...)):
    if variant not in MODELS:
        raise HTTPException(400, "variant must be colour or segmented")
    try:
        pil = Image.open(io.BytesIO(await image.read())).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(400, "Please upload a valid image.")
    extra = {}
    if variant == "segmented":
        masked, fallback, frac = grabcut_segment(pil)
        probs, cams, crop = run_model(MODELS[variant], masked)
        extra = {
            "segment_fallback": fallback,
            "mask_area_frac": round(frac, 6),
            "masked_image_b64": png_b64(masked),
        }
    else:
        probs, cams, crop = run_model(MODELS[variant], pil)
    if cams is not None:
        extra["gradcam_b64"] = png_b64(Image.fromarray(gradcam_overlay(cams[int(probs.argmax())], crop)))
    return {**one_result(probs, variant), **extra}


# Screen files. API routes above win; any other address shows the screen (Step 22).
DIST = Path(__file__).parent / "dist"
app.mount("/assets", StaticFiles(directory=str(DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def screen(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(404, "Not found")
    target = (DIST / full_path).resolve()
    if full_path and target.is_file() and DIST.resolve() in target.parents:
        return FileResponse(target)
    return FileResponse(DIST / "index.html")
