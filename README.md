<div align="center">

![LeafShift prototype in light and dark mode](docs/leafshift_showcase.gif)

<img src="docs/leafshift_logo.png" alt="LeafShift" width="260">

### Prototype app

**Tomato and potato leaf disease check from one photo, with a Grad-CAM heatmap of where the model looked.**

**[▶ Try the live app](https://leafshift-prototype.onrender.com)** · **[Main project: models, data and results](https://github.com/dsai-applied-ai-26-27/LeafShift)**

![How the prototype works](docs/leafshift_gallery.png)

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Vue 3](https://img.shields.io/badge/Vue%203-4FC08D?logo=vuedotjs&logoColor=white)
![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-005CED?logo=onnx&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

</div>

This repository holds the code of the app shown above, live at **https://leafshift-prototype.onrender.com**. It is the demo of the Applied AI team project **[LeafShift](https://github.com/dsai-applied-ai-26-27/LeafShift)** (ETF Sarajevo), where the models, data checks and results live.

Take or upload a photo of one tomato or potato leaf and see what the laboratory-trained ResNet18 predicts, as a colour photo or segmented with automatic background removal.

> Research prototype. Laboratory-trained model. Not a diagnosis.

## What it shows
- **Prediction and top 5** of the ten classes (8 tomato, 2 potato), with a confidence ring.
- **Uncertain flag** when confidence is below the team's frozen threshold (colour 0.999750, segmented 0.998127).
- **Grad-CAM heatmap** for the predicted class. In segmented mode, also the leaf photo the model actually saw.
- **Background removal fallback** message when GrabCut cannot find the leaf.
- Works on phone (camera or gallery) and desktop, light and dark mode.

## How it works
- **Screen:** Vue 3 (`frontend/`), built into `dist/`.
- **Backend:** FastAPI (`main.py`). `POST /api/predict` with `image` and `variant` (`colour` or `segmented`); `GET /api/health`.
- **Models:** the team's ResNet18 checkpoints in [`models/`](https://github.com/dsai-applied-ai-26-27/LeafShift/tree/main/models). A GitHub Action there ([`export-onnx.yml`](https://github.com/dsai-applied-ai-26-27/LeafShift/blob/main/.github/workflows/export-onnx.yml)) converts them to ONNX on every change, publishes them to the `onnx-latest` release and redeploys this app. The app downloads them from `MODEL_BASE_URL` at startup. ONNX instead of PyTorch keeps the app inside Render's free 512 MB tier.
- **Grad-CAM:** computed inside the ONNX model as a second output. For ResNet18 (global average pooling, then one linear layer) Grad-CAM at the last block equals `fc.weight[c] · A / 49` exactly, so no gradients are needed at run time. Colouring matches the team's `src/12_gradcam_eval.py` (jet colour map, 0.55 photo + 0.45 heatmap).
- **Segmentation:** `grabcut.py` from the team, unchanged.
- **Preparation:** Resize 256, CenterCrop 224, ImageNet mean and std, same as the team's notebooks.

## Checks done
- **Conversion:** largest probability difference PyTorch vs ONNX 1.2e-07 (colour) and 1.0e-13 (segmented); Grad-CAM map difference below 6e-07.
- **Same answers:** on 40 PlantDoc train photos (38 different sizes) in both modes, identical input tensors, same predicted class and same uncertain flag in 80/80 cases.
- **Grad-CAM:** against the team's captum pipeline on 42 photos, same class 42/42, largest pixel difference 3/255; on the live app, 0/255 on two test photos.
- **Speed and memory:** median 0.04 s (colour) and 0.49 s (segmented) per photo on a 2-core test machine; peak memory about 450 MB, including a 21-megapixel photo.

## Run locally
```bash
pip install -r requirements.txt
uvicorn main:app --port 10000
```
Open http://localhost:10000 (the models download from the team repository's release at every start, so it needs internet). To rebuild the screen: `cd frontend && npm install && npm run build`, then copy `frontend/dist` to `dist/`.

## Checksums (sha256)
| File | sha256 |
|---|---|
| resnet18_colour_best.pth | `6d5ab8f03eae8590382202a33096f5b0ebe7a21e715d2aefa30c6b6ee169e50c` |
| resnet18_segmented_best.pth | `4ffa1b281feee6774c8480a3cd4a01e95b793de6e4792a24efe23cfc996ad8f4` |
| resnet18_colour_best.onnx | `8cd0a61f8d473ff31d70d6f613e2c5a64d57111119045ac819f41a0a932171e6` |
| resnet18_segmented_best.onnx | `342804cc1b9b1ed98ec99fafbc0fe761363273e0907c178b24544be439fba21d` |

## Showcase files
All in [`docs/`](docs/): [GIF](docs/leafshift_showcase.gif), [video (MP4)](docs/leafshift_showcase.mp4), [light/dark split image](docs/leafshift_showcase_split.png) and [gallery](docs/leafshift_gallery.png), made from screenshots of the live app.

## Team
- **Emin Hadziabdic**, Data and Evaluation lead
- **Armin Memisevic**, ML and Prototyping lead
- **Muhammed Pasic**, Problem and Project lead

## AI use
The screen, backend, ONNX conversion, Grad-CAM export and these files were written with help from Claude (Anthropic's AI assistant) and checked against the team's PyTorch models.
