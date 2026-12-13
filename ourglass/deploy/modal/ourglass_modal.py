"""OurGlass model server on Modal.

One L4 GPU at most, asleep when nobody pours. The model server (ourglass/server/server.py) runs unchanged
inside the container on 127.0.0.1:7860; a small gate in front of it (gate.py) checks every request: it must
come through the page server on Fly (shared secret header), prompts are capped, pours are rate limited per
visitor and per day, and anything past the caps gets a 429 that the page turns into "the glass is resting".

Deploy with the Modal client in its own environment (not w2w), from the repo root:
    modal deploy ourglass/deploy/modal/ourglass_modal.py

Weights are not downloaded at start: they sit in the Modal volume "ourglass-weights". Our own files (the four
LoRAs, the Eye) are uploaded once; the public models are fetched once by fill_weights at the exact revisions
of the caches our laptop demo used (REVISIONS below), so the online model is the model from the demo.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
# Locally this file is <repo>/ourglass/deploy/modal/ourglass_modal.py. Inside a Modal container the same file is
# imported again from /root/ourglass_modal.py, where the repo is at /repo; the two local files the image names are
# copied to /root as well, so every path below exists in both places.
REPO = HERE.parents[2] if modal.is_local() else Path("/repo")

APP_NAME = "ourglass"
GPU = "L4"
IDLE_SECONDS = 120                           # GPU sleeps this long after the last request
INNER_PORT = 7860

weights = modal.Volume.from_name("ourglass-weights", create_if_missing=True)
WEIGHTS = "/weights"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install_from_requirements(str(HERE / "requirements-modal.txt"))
    .env({
        "HF_HOME": f"{WEIGHTS}/hf",
        "TORCH_HOME": f"{WEIGHTS}/torch",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "RECOLLECT_LORA_DIR": f"{WEIGHTS}/lora",           # <ID>/pytorch_lora_weights.safetensors x4
        "EYE_PROJECT_DIR": f"{WEIGHTS}/eye",               # the Eye's classifier, detector, object_list.csv
        "EYE_PYTHON": "/eye/bin/python",                   # the detector's own interpreter (ultralytics)
    })
    # The Eye's detector runs in its own Python with ultralytics, as in the laptop demo, on the CPU.
    .run_commands("python -m venv /eye",
                  # the same pins as the laptop demo's Eye Python: ultralytics 8.4.174, torch 2.11.0, torchvision 0.26.0
                  # (CPU builds here)
                  "/eye/bin/pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.11.0 torchvision==0.26.0",
                  "/eye/bin/pip install --no-cache-dir ultralytics==8.4.174 pillow==12.1.0")
    # the code the model server imports, in the same folder layout as the repo
    .add_local_dir(str(REPO / "milestone-2" / "exp1" / "src"), "/repo/milestone-2/exp1/src")
    .add_local_dir(str(REPO / "milestone-2" / "exp1" / "scripts"), "/repo/milestone-2/exp1/scripts")
    .add_local_dir(str(REPO / "ourglass" / "server"), "/repo/ourglass/server",
                   # the server needs its .py files only; the pages are served by Fly, not from the GPU
                   ignore=["**/__pycache__/**", "*.log", "recollect/**", "hero/**", "robustness/**",
                           "landing_bg/**", "hourglass_ink/**"])
    .add_local_file(str(HERE / "gate.py"), "/gate/gate.py")
    .add_local_file(str(HERE / "gate.py"), "/root/gate.py")
    .add_local_file(str(HERE / "requirements-modal.txt"), "/root/requirements-modal.txt")
)

app = modal.App(APP_NAME, image=image)


@app.cls(
    gpu=GPU,
    volumes={WEIGHTS: weights},
    secrets=[modal.Secret.from_name("ourglass-gate")],   # OURGLASS_GATE_KEY, shared with nginx on Fly
    scaledown_window=IDLE_SECONDS,
    max_containers=1,                        # never more than one GPU, whatever the traffic
    timeout=600,
)
@modal.concurrent(max_inputs=8)             # the server queues pours on one GPU lock itself
class OurGlass:
    @modal.enter()
    def start(self):
        t = time.time()
        self.proc = subprocess.Popen(
            [sys.executable, "/repo/ourglass/server/server.py", "--port", str(INNER_PORT)],
            stdout=sys.stdout, stderr=sys.stderr,
        )
        import urllib.request
        # A failed start must NOT raise: Modal would start another GPU container and loop. The container stays up,
        # answers 503 to everything (the page falls back to recorded runs) and sleeps after the idle window.
        self.error = ""
        while True:                          # models load, then one practice painting (about 20 to 40 s)
            if self.proc.poll() is not None:
                self.error = "demo-server exited during start-up"
                break
            if time.time() - t > 300:
                self.error = "demo-server did not answer /health in 300 s"
                self.proc.terminate()
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{INNER_PORT}/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(1)
        print(f"OurGlass START FAILED: {self.error}" if self.error else f"OurGlass warm in {time.time() - t:.0f} s", flush=True)

    @modal.exit()
    def stop(self):
        self.proc.terminate()

    @modal.asgi_app()
    def web(self):
        if getattr(self, "error", ""):
            from fastapi import FastAPI
            from fastapi.responses import JSONResponse
            down = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

            @down.api_route("/{path:path}", methods=["GET", "POST"])
            async def unavailable(path: str):
                return JSONResponse({"error": "The GPU server did not start."}, status_code=503)

            return down
        sys.path.insert(0, "/gate")
        from gate import make_gate
        return make_gate(f"http://127.0.0.1:{INNER_PORT}", modal.Dict.from_name("ourglass-limits", create_if_missing=True))


# ---------------------------------------------------------------- one-time weight fill (CPU, no GPU cost)
# The big models come straight from Hugging Face and PyTorch at the same revisions as the laptop's caches
# (pin REVISIONS to the laptop's snapshot hashes), so only our own small files are uploaded from the laptop:
#     modal volume put ourglass-weights <lora folder> /lora
#     modal volume put ourglass-weights <Eye project subset> /eye
# then:  modal run ourglass/deploy/modal/ourglass_modal.py::fill_weights
REVISIONS = {
    "stable-diffusion-v1-5/stable-diffusion-v1-5": "451f4fe16113bff5a5d2269ed5ad43b0592e9a14",   # laptop snapshots, Dec 10
    "openai/clip-vit-large-patch14": "32bd64288804d66eefd0ccbe215aa642df71cc41",
    "google/owlvit-base-patch32": "cbc355fb364588351c5d51c7f74465e8e7ec6f72",
}
TORCH_FILES = [
    "https://download.pytorch.org/models/fasterrcnn_resnet50_fpn_v2_coco-dd69338a.pth",
    "https://download.pytorch.org/models/alexnet-owt-7be5be79.pth",
    "https://download.pytorch.org/models/convnext_tiny-983f1562.pth",
]


@app.function(volumes={WEIGHTS: weights}, timeout=3600, retries=0,
              secrets=[modal.Secret.from_dict({"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0"})])
def fill_weights():
    os.environ["HF_HUB_OFFLINE"] = "0"          # the image sets these to 1 for serving; this one job is online
    os.environ["TRANSFORMERS_OFFLINE"] = "0"
    from huggingface_hub import snapshot_download
    import torch.hub
    for repo, rev in REVISIONS.items():
        print("fetching", repo, rev or "(main)", flush=True)
        # fp32 safetensors in the model folders, as the laptop has (5.2 GB for SD 1.5, safety_checker included);
        # not the root single-file checkpoints, the non-EMA UNet, fp16, or the .bin/flax/tf copies
        snapshot_download(repo, revision=rev, allow_patterns=["*.json", "*.txt", "*.safetensors", "*.model"],
                          ignore_patterns=["*.ckpt", "*.bin", "*fp16*", "*non_ema*", "v1-5-pruned*", "*.onnx",
                                           "*.msgpack", "*.h5"])
        # The server loads each model by name with HF offline, which resolves "main" through refs/main.
        # snapshot_download(revision=<hash>) does not write that file, so write it here.
        if rev:
            refs = Path(os.environ.get("HF_HOME", f"{WEIGHTS}/hf")) / "hub" / ("models--" + repo.replace("/", "--")) / "refs"
            refs.mkdir(parents=True, exist_ok=True)
            (refs / "main").write_text(rev)
            print("  refs/main ->", rev, "snapshot there:", (refs.parent / "snapshots" / rev).is_dir(), flush=True)
    os.makedirs(f"{WEIGHTS}/torch/hub/checkpoints", exist_ok=True)
    for url in TORCH_FILES:
        torch.hub.load_state_dict_from_url(url, progress=False, check_hash=True)
    weights.commit()
    print("weights ready", flush=True)
