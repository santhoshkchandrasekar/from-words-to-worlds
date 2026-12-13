"""Wide (768 x 512) versions of two landing backgrounds. The demo server only paints squares, so this loads the same
model itself: Stable Diffusion 1.5, DDIM 30 steps, guidance 7.5, no negative prompt, safety checker on, start noise
from a CUDA generator seeded with the seed. Writes wide_<prompt>_s<seed>.jpg and runs_wide.csv here.

    python make_wide.py        (w2w environment; needs about 3 GB of free GPU memory)
"""
import csv
from pathlib import Path

import torch
from diffusers import DDIMScheduler, StableDiffusionPipeline

HERE = Path(__file__).resolve().parent
SD_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
PROMPTS = {
    "fog": "fog over still water at dawn, muted tones, minimal",
    "macro": "macro of ink clouds in water, dark background, cinematic",
}
SEEDS = range(6)


def main():
    pipe = StableDiffusionPipeline.from_pretrained(SD_ID, dtype=torch.float16).to("cuda")
    pipe.scheduler = DDIMScheduler.from_config(pipe.scheduler.config)
    pipe.set_progress_bar_config(disable=True)
    with open(HERE / "runs_wide.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "prompt", "seed", "width", "height", "flagged"])
        for key, prompt in PROMPTS.items():
            for seed in SEEDS:
                g = torch.Generator("cuda").manual_seed(seed)
                out = pipe(prompt, num_inference_steps=30, guidance_scale=7.5, width=768, height=512, generator=g)
                flagged = bool(out.nsfw_content_detected and out.nsfw_content_detected[0])
                name = f"wide_{key}_s{seed}.jpg"
                out.images[0].save(HERE / name, quality=93)
                w.writerow([name, prompt, seed, 768, 512, int(flagged)])
                print(name, int(flagged), flush=True)


if __name__ == "__main__":
    main()
