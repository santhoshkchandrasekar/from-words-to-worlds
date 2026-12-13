"""The noise fields of a future line: the fresh noise each of the six futures adds at its fork step, shown as a tile.

futures.stream adds them to every future it sends:

    ev.update(noise_fields(studio.painter, ns, at, cpu=bool(CPU_NOISE)))

Fields: noise (the 4 x 64 x 64 draw mapped to colour, a 64 px PNG data URL), noiseStep (the fork step), sigma (DDIM's
noise amount at that step, eta 1) and sigmas (the amount at each later step).

What it returns is read only from the seed and the scheduler: it does not touch the painting, the GPU lock's work, or
the generator Painter.paint used. It costs one 4 x 64 x 64 draw and a 64 px PNG (about 1 ms on the CPU, 3 KB).
"""
import base64
import io

import numpy as np
import torch
from PIL import Image

ETA = 1.0
# SD 1.5's latent-to-RGB approximation (rows: latent channels 0 to 3; columns R, G, B), z scaled by a fixed 0.5 so
# +-2 standard deviations reach full range; one scale for all six tiles, so only the draw differs
LATENT_RGB = np.array([[0.298, 0.207, 0.208],
                       [0.187, 0.286, 0.173],
                       [-0.158, 0.189, 0.264],
                       [-0.184, -0.271, -0.473]], dtype=np.float32)
SCALE = 0.5


def first_draw(painter, ns, cpu=True):
    """The fresh noise DDIM adds at the fork step: Painter.paint makes a new generator seeded with ns and the
    scheduler's first step(eta=1, generator=g) draws randn of the latent's shape and dtype from it. A fresh generator
    with the same seed gives the same draw. cpu must match how the future was painted (futures.CPU_NOISE)."""
    dev = "cpu" if cpu else painter.device
    g = torch.Generator(dev).manual_seed(int(ns))
    return torch.randn((1, 4, 64, 64), generator=g, device=dev, dtype=painter.pipe.unet.dtype)


def tile_png(z):
    z = z.detach().float().cpu().numpy().reshape(4, 64, 64)
    rgb = np.clip(0.5 + SCALE * np.einsum("chw,cd->hwd", z, LATENT_RGB), 0.0, 1.0)
    buf = io.BytesIO()
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def sigmas(painter, at):
    """std_dev_t = eta * sqrt(variance(t, t - 1000 // 30)) at each step i from at to 29, from the painter's own
    scheduler (its timesteps are set by the paint just made)"""
    sch = painter.scheduler
    ts = [int(t) for t in sch.timesteps]
    ratio = sch.config.num_train_timesteps // len(ts)
    ac = sch.alphas_cumprod
    out = []
    for i in range(at, len(ts)):
        t, prev = ts[i], ts[i] - ratio
        a_t = float(ac[t])
        a_p = float(ac[prev]) if prev >= 0 else float(sch.final_alpha_cumprod)
        var = (1 - a_p) / (1 - a_t) * (1 - a_t / a_p)
        out.append(round(ETA * var ** 0.5, 4))
    return out


def noise_fields(painter, ns, at, cpu=True):
    """the four additive fields of a future line; {} if anything fails (the page then draws the six as before)"""
    try:
        s = sigmas(painter, int(at))
        return {"noise": tile_png(first_draw(painter, ns, cpu)), "noiseStep": int(at), "sigma": s[0], "sigmas": s}
    except Exception as e:          # never let the picture's tile stop a future
        print("noise_fields:", e)
        return {}
