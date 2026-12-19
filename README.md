# LeafShift prototype

Take or upload a photo of one tomato or potato leaf and see what the laboratory-trained
ResNet18 predicts (colour photo or segmented with automatic background removal).
Research prototype. Laboratory-trained model. Not a diagnosis.

Live app: https://leafshift-prototype.onrender.com

## How it works
- Screen: Vue 3, built into `dist/` (source kept separately).
- Backend: FastAPI (`main.py`). `POST /api/predict` with `image` and `variant` (`colour` or `segmented`); `GET /api/health`.
- Models: the team's ResNet18 checkpoints in `dsai-applied-ai-26-27/LeafShift` (`models/*.pth`).
  A GitHub Action there (`export-onnx.yml`) converts them to ONNX (same weights) on every change and
  publishes them to the `onnx-latest` release; this app downloads them from `MODEL_BASE_URL` at startup.
  ONNX is used instead of PyTorch so the app fits the 512 MB free tier on Render.
- Segmentation: `grabcut.py` from the team, unchanged.
- Classes, thresholds (`TAU`) and photo preparation are the same as the team's reference `model.py`.

## Checks done before deployment
- Conversion: largest probability difference PyTorch vs ONNX 1.2e-07 (colour), 1.7e-13 (segmented).
- On 40 PlantDoc train photos (38 different sizes) in both modes: identical input tensors, largest
  probability difference 3.3e-06, same predicted class and same uncertain flag in 80/80 cases.
- Peak memory about 450 MB (including a 21-megapixel photo).

## Checksums (sha256)
- resnet18_colour_best.pth    6d5ab8f03eae8590382202a33096f5b0ebe7a21e715d2aefa30c6b6ee169e50c
- resnet18_segmented_best.pth 4ffa1b281feee6774c8480a3cd4a01e95b793de6e4792a24efe23cfc996ad8f4
- resnet18_colour_best.onnx    1d48284bfb70136ba041704fa852fc8595c4d334ee9ba79801100b3526a04fb1
- resnet18_segmented_best.onnx eae93a82c14eaa85b78017e3603ddd53c6463c380283b4d748a03751bdc8aaf4

## AI use
The screen, backend, ONNX conversion and these files were written with help from Claude (AI assistant).
