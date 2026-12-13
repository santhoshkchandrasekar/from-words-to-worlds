"""Inference-time guards for the live demo. Nothing here retrains or changes the model's weights.

The demo paints with the Milestone 3 setting (Stable Diffusion 1.5, CLIP text encoder, DDIM 30 steps,
guidance 7.5). On prompts typed by an audience that setting fails in three ways we saw: a second subject
is dropped ("a cat and a dog" gives two cats), the safety checker blacks out the picture, and colours land
on the wrong object. `GuardedPainter` adds, on top of the team's `Painter`:

  * a fixed negative prompt (NEGATIVE) in place of the empty unconditional prompt;
  * Attend-and-Excite (Chefer et al., SIGGRAPH 2023) when a prompt names two or more things: during the
    first EXCITE_UNTIL steps the latent is nudged so that every named thing gets a strong peak in the
    16 x 16 cross-attention maps, which is what stops one subject from swallowing the other.

The retry on a blacked-out or incomplete picture lives in server.py (Studio.paint_stream), because it
needs the judge.

With `guard=False` the painter is the team's Painter unchanged, so `--plain` reproduces Milestone 3.
"""
import math

import numpy as np
import torch
import torch.nn.functional as F

from w2w.attention import RecordingCrossAttnProcessor
from w2w.rewind import Painter, Timeline

NEGATIVE = ("lowres, blurry, out of focus, deformed, disfigured, distorted, bad anatomy, extra limbs, "
            "mutated hands, watermark, signature, jpeg artifacts, nsfw, nude")

# Attend-and-Excite, scaled from the paper's 50 steps to our 30: alter the latent during the first half,
# refine harder at three steps until the weakest subject's peak attention reaches the threshold.
EXCITE_UNTIL = 15
REFINE = {0: 0.05, 6: 0.5, 12: 0.8}
REFINE_MAX_ITERS = 6
SCALE = 20.0
EXCITE_RES = 256           # 16 x 16 cross-attention layers: two in the down path, three in the up path
EXCITE_LAYERS = 5


class StopForward(Exception):
    pass


class _Collector:
    def __init__(self):
        self.on = False
        self.maps = []


class GuardProcessor:
    """The team's recording processor, plus a collect mode for Attend-and-Excite that keeps the
    conditional 16 x 16 attention with gradients and cuts the UNet pass short once it has all five."""

    def __init__(self, rec: RecordingCrossAttnProcessor, col: _Collector):
        self.rec, self.col = rec, col

    @property
    def inner(self):          # the stock processor under the recorder
        return self.rec.inner

    def __call__(self, attn, hidden_states, encoder_hidden_states=None, attention_mask=None, temb=None,
                 *args, **kwargs):
        if not self.col.on:
            return self.rec(attn, hidden_states, encoder_hidden_states, attention_mask, temb, *args, **kwargs)
        n = hidden_states.shape[1]
        if encoder_hidden_states is not None and n == EXCITE_RES:
            heads = attn.heads
            q = attn.to_q(hidden_states)
            k = attn.to_k(encoder_hidden_states)
            d = q.shape[-1] // heads
            q = q.view(1, n, heads, d).transpose(1, 2).float()
            k = k.view(1, -1, heads, d).transpose(1, 2).float()
            p = (torch.matmul(q, k.transpose(-1, -2)) * attn.scale).softmax(-1)   # (1, heads, n, 77)
            self.col.maps.append(p.mean(1)[0])                                     # (n, 77)
            if len(self.col.maps) >= EXCITE_LAYERS:
                raise StopForward
        return self.rec.inner(attn, hidden_states, encoder_hidden_states, attention_mask, temb, *args, **kwargs)


def _gauss3():
    x = torch.tensor([-1.0, 0.0, 1.0])
    g = torch.exp(-x ** 2 / (2 * 0.5 ** 2))
    g = g / g.sum()
    return (g[:, None] * g[None, :])[None, None]


class GuardedPainter(Painter):
    def __init__(self, pipe, device="cuda", steps=30, guidance=7.5, guard=True):
        super().__init__(pipe, device, steps=steps, guidance=guidance)
        self.guard = guard
        self.col = _Collector()
        if guard:
            pipe.unet.requires_grad_(False)
            self.recording = {n: (GuardProcessor(p, self.col) if isinstance(p, RecordingCrossAttnProcessor) else p)
                              for n, p in self.recording.items()}
            self._mode = None
        self._gauss = _gauss3().to(device)
        self.last_excite = {}

    @torch.no_grad()
    def embed(self, prompt):
        if not self.guard:
            return super().embed(prompt)
        pe, ne = self.pipe.encode_prompt(prompt, self.device, 1, True, negative_prompt=NEGATIVE)
        return pe, ne

    def _excite_loss(self, maps, groups, eot):
        """A&E loss: for each named thing, the peak of its smoothed, renormalised attention; the loss is
        1 minus the weakest peak. maps: list of (256, 77); groups: list of slot lists, one per thing;
        eot: the end-of-text slot."""
        a = torch.stack(maps).mean(0)                          # (256, 77)
        txt = (a[:, 1:eot] * 100).softmax(-1)                  # renormalise over the prompt's own tokens
        peaks = []
        for g in groups:
            m = txt[:, [s - 1 for s in g]].mean(-1).reshape(1, 1, 16, 16)
            m = F.conv2d(F.pad(m, (1, 1, 1, 1), mode="reflect"), self._gauss)
            peaks.append(m.max())
        peaks = torch.stack(peaks)
        return 1.0 - peaks.min(), peaks

    def _excite_once(self, lat, t, cond, groups, eot):
        unet = self.pipe.unet
        self.col.maps = []
        self.col.on = True
        try:
            with torch.enable_grad():
                x = lat.detach().clone().requires_grad_(True)
                try:
                    unet(x, t, encoder_hidden_states=cond)
                except StopForward:
                    pass
                loss, peaks = self._excite_loss(self.col.maps, groups, eot)
                (g,) = torch.autograd.grad(loss * 1024.0, x)
        finally:
            self.col.on = False
            self.col.maps = []
        return g.float() / 1024.0, float(loss.detach()), peaks.detach().float().cpu().numpy()

    @torch.no_grad()
    def paint(self, prompt, seed, record=True, safe=False, keep_x0=(), excite=None, **_):
        """Paint `prompt` from noise. excite: list of slot lists (one per named thing) for Attend-and-Excite,
        or None. Returns a Timeline like Painter.paint (no branching, previews or blending here)."""
        if not self.guard:
            return super().paint(prompt, seed, record=record, previews=False, safe=safe, keep_x0=keep_x0)
        pe, ne = self.embed(prompt)
        emb = torch.cat([ne, pe])
        sch = self.scheduler
        sch.set_timesteps(self.steps, device=self.device)
        ts = sch.timesteps
        lat = self.noise(seed) * sch.init_noise_sigma
        self._record(True)            # GuardProcessor in place; it records only when not collecting
        self.store.reset()
        tl = Timeline(prompt=prompt, seed=seed, start=0, timesteps=[int(t) for t in ts])
        keep = set(int(k) for k in keep_x0)
        eot = len(self.pipe.tokenizer(prompt)["input_ids"]) - 1
        scale_range = np.linspace(1.0, 0.5, len(ts))
        log = {"iters": 0, "peaks": None}
        for i in range(len(ts)):
            t = ts[i]
            if excite and i < EXCITE_UNTIL:
                step = SCALE * math.sqrt(scale_range[i])
                iters = REFINE_MAX_ITERS if i in REFINE else 1
                for _ in range(iters):
                    g, loss, peaks = self._excite_once(lat, t, pe, excite, eot)
                    log["iters"] += 1
                    log["peaks"] = peaks.round(3).tolist()
                    if i in REFINE and loss <= 1.0 - REFINE[i]:
                        break
                    if not torch.isfinite(g).all():
                        break
                    lat = (lat.float() - step * g).to(lat.dtype)
            tl.latents[i] = lat.detach().cpu()
            inp = sch.scale_model_input(torch.cat([lat] * 2), t)
            pred = self.pipe.unet(inp, t, encoder_hidden_states=emb, return_dict=False)[0]
            uncond, cond = pred.chunk(2)
            pred = uncond + self.guidance * (cond - uncond)
            out = sch.step(pred, t, lat, eta=0.0, return_dict=True)
            lat = out.prev_sample
            if i in keep:
                tl.x0[i] = out.pred_original_sample.detach().cpu()
            if record:
                self.store.end_step()
        tl.latents[len(ts)] = lat.detach().cpu()
        tl.final, tl.flagged = self.decode(lat, safe=safe, return_flag=True)
        if record:
            tl.maps = self.store.stacked()
        self.last_excite = log
        return tl
