"""Same classes, thresholds and photo preparation as the team's model.py,
but the ResNet18 weights run through onnxruntime instead of PyTorch
(needs far less memory, so it fits a 512 MB free host).

Grad-CAM: the ONNX models built by the team repo's src/13_export_onnx.py have a
second output with the Grad-CAM map of every class at layer4[-1]. The overlay
below follows src/12_gradcam_eval.py: predicted class, ReLU, divide by the peak,
bilinear upsampling to 224 x 224, matplotlib "jet", 0.55 photo + 0.45 colour."""
import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

CLASSES = [
    "Tomato healthy", "Tomato bacterial spot", "Tomato early blight",
    "Tomato late blight", "Tomato leaf mold", "Tomato Septoria leaf spot",
    "Tomato mosaic virus", "Tomato yellow leaf curl virus",
    "Potato early blight", "Potato late blight",
]
TAU = {"colour": 0.999750, "segmented": 0.998127}
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def _jet_lut(n=256):
    """matplotlib's "jet" colormap as a 256-entry lookup table (same segment data)."""
    segs = {
        "r": [(0, 0), (0.35, 0), (0.66, 1), (0.89, 1), (1, 0.5)],
        "g": [(0, 0), (0.125, 0), (0.375, 1), (0.64, 1), (0.91, 0), (1, 0)],
        "b": [(0, 0.5), (0.11, 1), (0.34, 1), (0.65, 0), (1, 0)],
    }
    x = np.linspace(0, 1, n)
    return np.stack([np.interp(x, *zip(*segs[c])) for c in "rgb"], axis=1)


JET = _jet_lut()


def preprocess(pil_rgb):
    """Equal to torchvision Resize(256) + CenterCrop(224) + ToTensor + Normalize.
    Returns the model input and the 224 x 224 crop the model sees."""
    w, h = pil_rgb.size
    short, long = (w, h) if w <= h else (h, w)
    new_long = int(256 * long / short)
    size = (256, new_long) if w <= h else (new_long, 256)
    if size != (w, h):
        pil_rgb = pil_rgb.resize(size, Image.BILINEAR)
    w, h = pil_rgb.size
    top, left = int(round((h - 224) / 2.0)), int(round((w - 224) / 2.0))
    crop = np.asarray(pil_rgb.crop((left, top, left + 224, top + 224)), dtype=np.uint8)
    x = (crop.astype(np.float32) / 255.0 - MEAN) / STD
    return x.transpose(2, 0, 1)[None].astype(np.float32), crop


def load_model(path):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    return ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])


def predict(session, pil_rgb):
    """Returns (probabilities, Grad-CAM maps per class or None, 224 crop)."""
    x, crop = preprocess(pil_rgb)
    outs = session.run(None, {"x": x})
    z = outs[0][0].astype(np.float64)
    e = np.exp(z - z.max())
    cams = outs[1][0] if len(outs) > 1 else None  # older ONNX files have no cam output
    return e / e.sum(), cams, crop


def predict_probs(session, pil_rgb):
    return predict(session, pil_rgb)[0]


def gradcam_overlay(cam7, crop):
    m = np.maximum(cam7.astype(np.float32), 0)
    if m.max() > 0:
        m = m / m.max()
    heat = cv2.resize(m, (224, 224), interpolation=cv2.INTER_LINEAR)  # = bilinear, align_corners=False
    idx = np.clip((heat * 256).astype(np.int64), 0, 255)  # matplotlib's colormap indexing
    color = JET[idx] * 255
    return (0.55 * crop.astype(np.float64) + 0.45 * color).astype(np.uint8)


def one_result(probs, variant):
    order = probs.argsort()[::-1]
    conf = float(probs[order[0]])
    return {
        "variant": variant,
        "predicted_class": CLASSES[order[0]],
        "confidence": round(conf, 6),
        "top5": [{"class": CLASSES[i], "prob": round(float(probs[i]), 6)} for i in order[:5]],
        "uncertain": bool(conf < TAU[variant]),
    }
