<script setup>
import { ref, computed, onBeforeUnmount } from "vue";

const variant = ref("colour");
const file = ref(null);
const previewUrl = ref("");
const cameraOn = ref(false);
const cameraError = ref("");
const loading = ref(false);
const slow = ref(false);
const error = ref("");
const result = ref(null);
const dragging = ref(false);
const video = ref(null);
const fileInput = ref(null);
let stream = null;
let slowTimer = null;

function setFile(f) {
  file.value = f;
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
  previewUrl.value = f ? URL.createObjectURL(f) : "";
  result.value = null;
  error.value = "";
}

function pickFile() { fileInput.value && fileInput.value.click(); }

function onUpload(e) {
  const f = e.target.files && e.target.files[0];
  if (f) { stopCamera(); setFile(f); }
  e.target.value = "";
}

function onDrop(e) {
  dragging.value = false;
  const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
  if (f && f.type.startsWith("image/")) { stopCamera(); setFile(f); }
}

async function startCamera() {
  cameraError.value = "";
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    cameraError.value = "Camera is not available in this browser. Use Upload photo instead.";
    return;
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false });
    cameraOn.value = true;
    requestAnimationFrame(() => { if (video.value) { video.value.srcObject = stream; video.value.play(); } });
  } catch (e) {
    cameraError.value = "Camera permission was denied or no camera was found. Use Upload photo instead.";
    stopCamera();
  }
}

function stopCamera() {
  if (stream) stream.getTracks().forEach((t) => t.stop());
  stream = null;
  cameraOn.value = false;
}

function capture() {
  const v = video.value;
  if (!v || !v.videoWidth) return;
  const c = document.createElement("canvas");
  c.width = v.videoWidth; c.height = v.videoHeight;
  c.getContext("2d").drawImage(v, 0, 0);
  c.toBlob((blob) => {
    stopCamera();
    if (blob) setFile(new File([blob], "camera.jpg", { type: "image/jpeg" }));
  }, "image/jpeg", 0.92);
}

function chooseVariant(v) { variant.value = v; result.value = null; error.value = ""; }

async function send() {
  if (!file.value || loading.value) return;
  loading.value = true; slow.value = false; error.value = ""; result.value = null;
  slowTimer = setTimeout(() => (slow.value = true), 6000);
  try {
    const form = new FormData();
    form.append("image", file.value);
    form.append("variant", variant.value);
    const res = await fetch("/api/predict", { method: "POST", body: form });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "The check failed. Please try again.");
    result.value = data;
    requestAnimationFrame(() => document.getElementById("result")?.scrollIntoView({ behavior: "smooth", block: "start" }));
  } catch (e) {
    error.value = e.message || "The check failed. Please try again.";
  } finally {
    clearTimeout(slowTimer);
    loading.value = false; slow.value = false;
  }
}

// Truncate instead of rounding, so 0.99970 shows 99.97% and never a misleading 100.00%.
const pct = (p) => (Math.floor(p * 10000) / 100).toFixed(2) + "%";
const RING = 2 * Math.PI * 52;
const ringOffset = computed(() => (result.value ? RING * (1 - result.value.confidence) : RING));
const variantLabel = (v) => (v === "colour" ? "Colour photo" : "Segmented");

onBeforeUnmount(() => { stopCamera(); clearTimeout(slowTimer); });
</script>

<template>
  <div class="page">
    <header class="hero">
      <div class="brand">
        <svg class="mark" viewBox="0 0 48 48" aria-hidden="true">
          <rect width="48" height="48" rx="14" />
          <path d="M13 35c0-12 8-20 22-21-1 14-9 21-22 21zm0 0 11-11" />
        </svg>
        <span class="eyebrow">LeafShift · research prototype</span>
      </div>
      <h1>LeafShift leaf check</h1>
      <p class="sub">Take or upload a photo of one tomato or potato leaf to see what the model predicts.</p>
    </header>

    <main class="card">
      <section aria-labelledby="step1">
        <h2 id="step1" class="step"><span>1</span> Photo</h2>

        <div v-if="cameraOn" class="camera">
          <video ref="video" playsinline muted></video>
          <div class="row">
            <button class="btn ghost" @click="stopCamera">Cancel</button>
            <button class="btn primary" @click="capture">
              <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="7" /></svg>
              Capture photo
            </button>
          </div>
        </div>

        <template v-else>
          <div
            class="drop"
            :class="{ over: dragging, filled: previewUrl }"
            @dragover.prevent="dragging = true"
            @dragleave.prevent="dragging = false"
            @drop.prevent="onDrop"
          >
            <img v-if="previewUrl" :src="previewUrl" alt="Selected leaf photo" />
            <div v-else class="empty">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 16l4.5-4.5a2 2 0 0 1 2.8 0L16 16m-2-2 1.5-1.5a2 2 0 0 1 2.8 0L20 14M4 6h16v12H4z" /><circle cx="9" cy="9" r="1.2" /></svg>
              <p>One leaf, filling most of the frame</p>
              <small>Drop a photo here, or use the buttons below</small>
            </div>
          </div>
          <div class="row">
            <button class="btn" @click="startCamera">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-2h6l2 2h3v11H4z" /><circle cx="12" cy="13" r="3.5" /></svg>
              Use camera
            </button>
            <button class="btn" @click="pickFile">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V4m0 0-4 4m4-4 4 4M5 20h14" /></svg>
              Upload photo
            </button>
            <input ref="fileInput" type="file" accept="image/*" @change="onUpload" hidden />
          </div>
          <p v-if="cameraError" class="note" role="status">{{ cameraError }}</p>
        </template>
      </section>

      <section aria-labelledby="step2">
        <h2 id="step2" class="step"><span>2</span> Model</h2>
        <div class="toggle" role="radiogroup" aria-labelledby="step2">
          <button class="opt" :class="{ on: variant === 'colour' }" role="radio" :aria-checked="variant === 'colour'" @click="chooseVariant('colour')">
            <span class="dot" aria-hidden="true"></span>
            <span class="txt"><strong>Colour photo</strong><small>The photo as taken</small></span>
          </button>
          <button class="opt" :class="{ on: variant === 'segmented' }" role="radio" :aria-checked="variant === 'segmented'" @click="chooseVariant('segmented')">
            <span class="dot" aria-hidden="true"></span>
            <span class="txt"><strong>Segmented (auto background removal)</strong><small>Leaf cut out, background black</small></span>
          </button>
        </div>
      </section>

      <button class="btn primary send" :disabled="!file || loading" @click="send">
        <span v-if="loading" class="spin" aria-hidden="true"></span>
        {{ loading ? "Checking…" : "Check this leaf" }}
      </button>
      <p v-if="slow" class="note center" role="status">Waking up the server - the first check after a quiet period can take up to a minute.</p>
      <p v-if="error" class="err" role="alert">{{ error }}</p>
    </main>

    <section v-if="result" id="result" class="card result" aria-live="polite">
      <div v-if="result.uncertain" class="banner amber" role="status">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4 2.5 20h19zM12 10v4m0 3v.01" /></svg>
        Uncertain - low confidence, result may be wrong.
      </div>
      <div v-if="result.segment_fallback" class="banner gray" role="status">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v5m0 3v.01" /></svg>
        Background removal failed, showing original photo.
      </div>

      <div class="headline">
        <div class="ring" :class="{ warn: result.uncertain }">
          <svg viewBox="0 0 120 120" aria-hidden="true">
            <circle class="track" cx="60" cy="60" r="52" />
            <circle class="fill" cx="60" cy="60" r="52" :stroke-dasharray="RING" :stroke-dashoffset="ringOffset" />
          </svg>
          <div class="ring-label"><strong>{{ pct(result.confidence) }}</strong><small>confidence</small></div>
        </div>
        <div class="what">
          <p class="label">Predicted · {{ variantLabel(result.variant) }}</p>
          <p class="cls">{{ result.predicted_class }}</p>
          <p class="chip" :class="result.uncertain ? 'chip-warn' : 'chip-ok'">
            {{ result.uncertain ? "▲ Below the confidence threshold" : "● Above the confidence threshold" }}
          </p>
        </div>
      </div>

      <h3 class="label">Top 5</h3>
      <ol class="top5">
        <li v-for="(t, i) in result.top5" :key="t.class" :class="{ first: i === 0 }">
          <div class="line"><span>{{ t.class }}</span><span class="p">{{ pct(t.prob) }}</span></div>
          <span class="bar"><span :style="{ width: Math.max(t.prob * 100, 0.6) + '%' }"></span></span>
        </li>
      </ol>

      <div v-if="result.gradcam_b64" class="cam">
        <h3 class="label">Where the model looked · Grad-CAM</h3>
        <div class="compare" :class="{ single: !result.masked_image_b64 }">
          <figure>
            <img :src="'data:image/png;base64,' + result.gradcam_b64" :alt="'Grad-CAM heatmap for ' + result.predicted_class" />
            <figcaption>Grad-CAM for {{ result.predicted_class }}</figcaption>
          </figure>
          <figure v-if="result.masked_image_b64">
            <img :src="'data:image/png;base64,' + result.masked_image_b64" alt="Photo the model saw after background removal" />
            <figcaption>Photo the model saw</figcaption>
          </figure>
        </div>
        <div class="legend" aria-hidden="true"><span>low</span><i></i><span>high attention</span></div>
        <p class="hint">Red areas pushed the model most towards this prediction. Attention on the background instead of the leaf is a warning sign.</p>
      </div>
      <div v-else-if="result.masked_image_b64" class="compare single">
        <figure>
          <img :src="'data:image/png;base64,' + result.masked_image_b64" alt="Photo the model saw after background removal" />
          <figcaption>Photo the model saw</figcaption>
        </figure>
      </div>
    </section>

    <footer>Research prototype. Laboratory-trained model. Not a diagnosis.</footer>
  </div>
</template>

<style>
:root {
  --bg: #f3f6f2; --bg2: #e6efe6; --card: #ffffff; --ink: #142017; --muted: #5b6b5f; --line: #dde6dd;
  --brand: #1f7a3e; --brand-ink: #ffffff; --brand-soft: #e7f3ea; --brand-deep: #14532d;
  --amber-bg: #fff6dc; --amber-ink: #6b4a00; --amber-line: #f0cd6a;
  --gray-bg: #eef0ef; --gray-ink: #3a403c; --gray-line: #cfd5d1;
  --shadow: 0 1px 2px rgba(16,40,22,.06), 0 8px 28px rgba(16,40,22,.08);
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0d1410; --bg2: #13201a; --card: #16201a; --ink: #e8f0ea; --muted: #9db0a2; --line: #26352b;
    --brand: #3fa463; --brand-ink: #06130a; --brand-soft: #1b3324; --brand-deep: #bbf7d0;
    --amber-bg: #33280c; --amber-ink: #ffd877; --amber-line: #6b5414;
    --gray-bg: #222a25; --gray-ink: #d4dbd6; --gray-line: #39443d;
    --shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 28px rgba(0,0,0,.35);
  }
}
* { box-sizing: border-box; }
html, body { margin: 0; }
body {
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  color: var(--ink); -webkit-font-smoothing: antialiased;
  background: linear-gradient(180deg, var(--bg2) 0, var(--bg) 460px) no-repeat, var(--bg);
  min-height: 100vh;
}
.page { max-width: 620px; margin: 0 auto; padding: max(20px, env(safe-area-inset-top)) 16px calc(28px + env(safe-area-inset-bottom)); }
.hero { padding: 12px 4px 18px; }
.brand { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
.mark { width: 34px; height: 34px; }
.mark rect { fill: var(--brand-deep); }
.mark path { fill: none; stroke: var(--bg); stroke-width: 3.4; stroke-linecap: round; stroke-linejoin: round; }
.eyebrow { font-size: .78rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
h1 { font-size: clamp(1.9rem, 6vw, 2.4rem); line-height: 1.1; margin: 0 0 8px; letter-spacing: -.02em; color: var(--brand-deep); }
.sub { margin: 0; color: var(--muted); font-size: 1.02rem; line-height: 1.5; }

.card { background: var(--card); border: 1px solid var(--line); border-radius: 20px; padding: 18px; box-shadow: var(--shadow); }
.card + .card { margin-top: 16px; }
section + section { margin-top: 20px; }
.step { display: flex; align-items: center; gap: 8px; font-size: .85rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 0 0 10px; }
.step span { display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--brand-soft); color: var(--brand); font-size: .75rem; }

.drop { position: relative; border: 2px dashed var(--line); border-radius: 16px; min-height: 190px; display: grid; place-items: center; overflow: hidden; background: var(--bg); transition: border-color .15s, background .15s; }
.drop.over { border-color: var(--brand); background: var(--brand-soft); }
.drop.filled { border-style: solid; background: #000; }
.drop img { width: 100%; max-height: 52vh; object-fit: contain; display: block; }
.empty { text-align: center; color: var(--muted); padding: 22px; }
.empty svg { width: 42px; height: 42px; fill: none; stroke: var(--brand); stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
.empty p { margin: 8px 0 2px; font-weight: 600; color: var(--ink); }
.empty small { font-size: .85rem; }

.row { display: flex; gap: 10px; margin-top: 12px; }
.btn { flex: 1; min-height: 50px; display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding: 10px 10px; white-space: nowrap; font: inherit; font-size: 1rem; font-weight: 650; border-radius: 14px; border: 1.5px solid var(--line); background: var(--card); color: var(--ink); cursor: pointer; transition: transform .06s, border-color .15s, background .15s; }
.btn:hover { border-color: var(--brand); }
.btn:active { transform: scale(.98); }
.btn svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.btn.primary { background: var(--brand); border-color: var(--brand); color: var(--brand-ink); }
.btn.primary svg { fill: currentColor; stroke: none; }
.btn.ghost { flex: 0 0 auto; }
.btn:disabled { opacity: .45; cursor: not-allowed; transform: none; }
.btn:focus-visible, .opt:focus-visible { outline: 3px solid var(--brand); outline-offset: 2px; }
.send { width: 100%; margin-top: 20px; min-height: 56px; font-size: 1.08rem; }
.spin { width: 18px; height: 18px; border-radius: 50%; border: 2.5px solid currentColor; border-right-color: transparent; animation: spin .8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.camera { display: grid; gap: 0; }
.camera video { width: 100%; max-height: 58vh; object-fit: cover; border-radius: 16px; background: #000; }

.toggle { display: grid; gap: 10px; }
.opt { display: flex; align-items: center; gap: 12px; min-height: 60px; padding: 10px 14px; text-align: left; font: inherit; color: var(--ink); background: var(--card); border: 1.5px solid var(--line); border-radius: 14px; cursor: pointer; transition: border-color .15s, background .15s; }
.opt.on { border-color: var(--brand); background: var(--brand-soft); }
.dot { flex: 0 0 22px; height: 22px; border-radius: 50%; border: 2px solid var(--muted); display: grid; place-items: center; }
.opt.on .dot { border-color: var(--brand); }
.opt.on .dot::after { content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--brand); }
.txt { display: grid; gap: 2px; }
.txt strong { font-size: 1rem; }
.txt small { color: var(--muted); font-size: .86rem; }

.note { color: var(--muted); font-size: .92rem; margin: 10px 2px 0; }
.note.center { text-align: center; }
.err { color: #c2412d; font-weight: 600; margin: 12px 2px 0; }

.banner { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-radius: 12px; font-weight: 650; margin-bottom: 10px; border: 1px solid; line-height: 1.35; }
.banner svg { flex: 0 0 22px; width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.banner.amber { background: var(--amber-bg); color: var(--amber-ink); border-color: var(--amber-line); }
.banner.gray { background: var(--gray-bg); color: var(--gray-ink); border-color: var(--gray-line); }

.headline { display: flex; align-items: center; gap: 18px; margin: 8px 0 18px; }
.ring { position: relative; flex: 0 0 118px; height: 118px; }
.ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
.ring .track { fill: none; stroke: var(--line); stroke-width: 10; }
.ring .fill { fill: none; stroke: var(--brand); stroke-width: 10; stroke-linecap: round; transition: stroke-dashoffset .6s ease; }
.ring.warn .fill { stroke: #d99a00; }
.ring-label { position: absolute; inset: 0; display: grid; place-content: center; text-align: center; }
.ring-label strong { font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.ring-label small { color: var(--muted); font-size: .75rem; }
.label { margin: 0; font-size: .78rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
.cls { font-size: clamp(1.4rem, 5vw, 1.75rem); font-weight: 750; margin: 4px 0 8px; line-height: 1.15; letter-spacing: -.01em; }
.chip { display: inline-block; margin: 0; padding: 4px 10px; border-radius: 999px; font-size: .82rem; font-weight: 600; }
.chip-ok { background: var(--brand-soft); color: var(--brand); }
.chip-warn { background: var(--amber-bg); color: var(--amber-ink); }

h3.label { margin-bottom: 10px; }
.top5 { list-style: none; padding: 0; margin: 0; display: grid; gap: 12px; }
.line { display: flex; justify-content: space-between; gap: 10px; font-size: .95rem; margin-bottom: 5px; }
.first .line { font-weight: 700; }
.p { color: var(--muted); font-variant-numeric: tabular-nums; }
.bar { display: block; height: 9px; background: var(--line); border-radius: 99px; overflow: hidden; }
.bar span { display: block; height: 100%; background: var(--brand); opacity: .55; border-radius: 99px; transition: width .6s ease; }
.first .bar span { opacity: 1; }

.compare { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 20px; }
figure { margin: 0; }
figure img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 12px; background: #000; display: block; border: 1px solid var(--line); }
figcaption { margin-top: 6px; font-size: .82rem; color: var(--muted); text-align: center; }

.cam { margin-top: 22px; }
.cam h3.label { margin-bottom: 10px; }
.compare.single { grid-template-columns: 1fr; }
.compare.single figure img { aspect-ratio: 1; max-width: 360px; margin: 0 auto; }
.cam .compare { margin-top: 0; }
.legend { display: flex; align-items: center; gap: 8px; margin-top: 12px; font-size: .78rem; color: var(--muted); }
.legend i { flex: 1; height: 8px; border-radius: 99px; background: linear-gradient(90deg, #00007f, #0000ff 11%, #00ffff 36%, #7fff7f 50%, #ffff00 64%, #ff0000 89%, #7f0000); }
.hint { margin: 8px 0 0; font-size: .86rem; color: var(--muted); line-height: 1.45; }
footer { margin-top: 24px; font-size: .88rem; color: var(--muted); text-align: center; }
@media (min-width: 640px) { .card { padding: 24px; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
