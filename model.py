"""Same classes, thresholds and photo preparation as the team's model.py,
but the ResNet18 weights run through onnxruntime instead of PyTorch
(needs far less memory, so it fits a 512 MB free host)."""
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


def preprocess(pil_rgb):
    """Equal to torchvision Resize(256) + CenterCrop(224) + ToTensor + Normalize."""
    w, h = pil_rgb.size
    short, long = (w, h) if w <= h else (h, w)
    new_long = int(256 * long / short)
    size = (256, new_long) if w <= h else (new_long, 256)
    if size != (w, h):
        pil_rgb = pil_rgb.resize(size, Image.BILINEAR)
    w, h = pil_rgb.size
    top, left = int(round((h - 224) / 2.0)), int(round((w - 224) / 2.0))
    pil_rgb = pil_rgb.crop((left, top, left + 224, top + 224))
    x = (np.asarray(pil_rgb, dtype=np.float32) / 255.0 - MEAN) / STD
    return x.transpose(2, 0, 1)[None].astype(np.float32)


def load_model(path):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    return ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])


def predict_probs(session, pil_rgb):
    z = session.run(None, {"x": preprocess(pil_rgb)})[0][0].astype(np.float64)
    e = np.exp(z - z.max())
    return e / e.sum()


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
