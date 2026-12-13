# Generated gallery

<img src="figures/rewind.gif" width="360" alt="A bird and a clock in a garden: thirty steps from noise, a rewind to step 8, and six new futures">

<sub><i>a bird and a clock in a garden</i>, seed 5: thirty steps from noise, a painting that lost the bird, a rewind to step 8 and six new futures. Recorded from the OurGlass demo.</sub>

A curated set of pictures from *Time Travel Inside a Diffusion Model* (IE 7615, Group 7): the clearest example of each result, the best pictures of the final model, and the failures that taught us the most. The same set, laid out as a 26-page book, is [generated-gallery.pdf](generated-gallery.pdf).

**How the pictures were chosen.** Two sets are not chosen at all: the uncurated final-model pictures follow a fixed random order, and our own objects are shown at seed id 0, fixed before we looked. Everything else was picked by eye to show one thing clearly, and each caption says which. Nothing is edited, retouched or upscaled: every picture is the model's 512 by 512 output, saved here as JPEG.

**How every picture was made.** Stable Diffusion 1.5 in float16, DDIM with leading spacing, 30 steps, guidance 7.5, 512 by 512, safety checker on (protocol m2-v1). Seed = 100,000 x seed id + the caption or prompt key, with the starting noise drawn on the CPU, so anyone can paint the same picture again. The OurGlass demo recordings use the same model and sampler with the demo's own seed.

**Figures.** Two parts of this gallery show the demo's recorded data rather than pictures: the attention maps in section 1 and the noise in section 2. `figures/` holds them, with the moving header above and the hourglass marks; each is labelled as what it is.

**Files.** `images/` holds the pictures, one folder per set. `manifest.csv` lists every picture with its prompt, model, seed, step, judge verdicts, what we saw by eye, the file it came from and the SHA-256 of the JPEG here. Source paths start at the repository root: the demo recordings under `ourglass/web/og-rec/` are in this repository; folders named `data/` and the Milestone 3 run folders (listed in `milestone-3/logs/images_all.csv`) are too large for git and stay on our shared Drive.

## Contents

1. [Thirty steps from noise to a picture](#01-thirty-steps-from-noise-to-a-picture)
2. [Rewinding: bringing the lost object back](#02-rewinding-bringing-the-lost-object-back)
3. [Rewind, then edit the sentence](#03-rewind-then-edit-the-sentence)
4. [The final model, uncurated](#04-the-final-model-uncurated)
5. [The final model, chosen by eye](#05-the-final-model-chosen-by-eye)
6. [Four text encoders, same noise](#06-four-text-encoders-same-noise)
7. [Two things become one](#07-two-things-become-one)
8. [Our own objects](#08-our-own-objects)
9. [Where it breaks](#09-where-it-breaks)

## 01 Thirty steps from noise to a picture

We typed *a bird and a clock in a garden* into the OurGlass demo with seed 5 and recorded the picture it shows at each of its 30 steps. Step 0 is pure noise; within four steps a round shape sits where the clock will be. The bird never arrives: the judge finds the clock (Faster R-CNN 0.997) and not the bird.

<table>
<tr>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-00.jpg" width="72"><br><sub>Step 0</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-01.jpg" width="72"><br><sub>Step 1</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-02.jpg" width="72"><br><sub>Step 2</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-04.jpg" width="72"><br><sub>Step 4</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-06.jpg" width="72"><br><sub>Step 6</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-08.jpg" width="72"><br><sub>Step 8</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-12.jpg" width="72"><br><sub>Step 12</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-16.jpg" width="72"><br><sub>Step 16</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-22.jpg" width="72"><br><sub>Step 22</sub></td>
<td valign="top"><img src="images/01-forming/bird-and-clock-step-30.jpg" width="72"><br><sub>Step 30</sub></td>
</tr>
</table>

### Where the word went

The demo also recorded each word's cross-attention at every step. Colour shows where a word looks (each map scaled to its own range); the percentage is its share of the three nouns' attention. *bird* rose from 19% to 34%, mostly at the expense of *garden*, and from step 12 it gathers on the clock's left edge. This painting never gets its bird; the rewinds in section 2 do, and all seven birds they bring back from steps 8 and 12 sit at the clock's left or just below it. *clock* sits on the clock face from step 1. One run, read with care: across the test set, the step where a word's attention settles was no better a point of no return than a shuffled one (H2, p 0.45 after Holm).

<img src="figures/where-the-word-went.jpg" width="820">

## 02 Rewinding: bringing the lost object back

When a word goes missing, rewind to an earlier step, add fresh noise and let the model finish again, six times. Rewind early and the object often returns in a new picture; rewind late and the picture stays but the object seldom returns. Across the 184 failing paintings of our pre-registered test (E2), the lost object came back in 49%, 43%, 31% and 23% of futures from steps 0, 4, 8 and 12, the picture was kept in 1%, 10%, 53% and 92%, and both happened in 0.1%, 3.3%, 13.3% and 19.6% (step 12 was outside the registered comparison). The small hourglass beside each row holds those rates: sand on top for the object coming back, below for the picture kept. We chose the three measured cases because step 8 worked in them; the train is a case where step 12 wins. Late rescues need a second look. For a cat lying in a chair and a white dog on a wooden bench, the judge counts step 12 rescues, but the futures are near copies of first paintings that already had the chair and the bench: the judge changed its mind, not the picture. Under each future: the judge (Faster R-CNN at least 0.5 or OWL-ViT at least 0.1; the demo uses its own stricter rule), whether the picture was kept (LPIPS to the first painting under 0.40), and whether we can see the object ourselves.

### The bird comes back at step 8 (OurGlass demo, seed 5)

*a bird and a clock in a garden*. Rewinding to steps 0 and 4 brings the bird but repaints the clock and the garden. From step 8 the layout holds, a round clock high in the middle over a post and flowers, though its rim and post change, and the bird returns in five of six futures. From step 12 the picture barely moves, and the bird is back in two.

<img src="images/02-rewinding/bird-and-clock/first-painting.jpg" width="220"><br><sub>First painting</sub>

<table>
<tr>
<td valign="top" width="96"><sub>Step 0<br>bird in 4 of 6<br>new picture<br><br><img src="figures/hourglass-step-00.png" width="16"><br>all 184: back 49%, kept 1%, both 0.1%</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-1.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-2.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-3.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-4.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-5.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-00-future-6.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 4<br>bird in 4 of 6<br>new picture<br><br><img src="figures/hourglass-step-04.png" width="16"><br>all 184: back 43%, kept 10%, both 3.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-1.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-2.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-3.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-4.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-5.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-04-future-6.jpg" width="96"><br><sub>judge: unsure<br><b>bird seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 8<br>bird in 5 of 6<br>same layout<br><br><img src="figures/hourglass-step-08.png" width="16"><br>all 184: back 31%, kept 53%, both 13.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-1.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-2.jpg" width="96"><br><sub>judge: unsure<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-3.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-4.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-5.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-6.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 12<br>bird in 2 of 6<br>same picture<br><br><img src="figures/hourglass-step-12.png" width="16"><br>all 184: back 23%, kept 92%, both 19.6%</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-1.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-2.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-3.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-4.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-5.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-12-future-6.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
</tr>
</table>

### The noise behind each future

All six step-8 futures start from the same half-made picture; what sets them apart is the fresh noise each one draws there. Top row: that exact noise as the demo recorded it (the first draw of each future's noise seed, 4 by 64 by 64 numbers through Stable Diffusion's latent-to-colour approximation). Bottom row: the future it became. Five of these six patches of static grew a bird.

<table>
<tr>
<td valign="top" width="96"><sub>noise at step 8</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-1.png" width="96"><br><sub>seed 40644</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-2.png" width="96"><br><sub>seed 40645</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-3.png" width="96"><br><sub>seed 40646</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-4.png" width="96"><br><sub>seed 40647</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-5.png" width="96"><br><sub>seed 40648</sub></td>
<td valign="top"><img src="figures/noise-step-08-future-6.png" width="96"><br><sub>seed 40649</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>the future</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-1.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-2.jpg" width="96"><br><sub>judge: unsure<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-3.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-4.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-5.jpg" width="96"><br><sub>judge: missed<br>no bird</sub></td>
<td valign="top"><img src="images/02-rewinding/bird-and-clock/step-08-future-6.jpg" width="96"><br><sub>judge: found<br><b>bird seen</b></sub></td>
</tr>
</table>

### The man walks back in (E2, seed 515961)

*A man standing next to an elephant with a long trunk.* An elephant alone on a sepia plain. The man is missing. From step 8 the elephant, the light and the horizon stay put, and a man appears in three of six futures: a row of small figures on the horizon, a man in an orange shirt under the trunk, and a man standing to the left. From step 12 none. At step 0, future 1, the judge counts a man, but what it sees is the elephant's front legs drawn like a pair of trousers.

<img src="images/02-rewinding/man-and-elephant/first-painting.jpg" width="220"><br><sub>First painting</sub>

<table>
<tr>
<td valign="top" width="96"><sub>Step 0<br>man in 4 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-00.png" width="16"><br>all 184: back 49%, kept 1%, both 0.1%</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-1.jpg" width="96"><br><sub>judge: found, changed<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-2.jpg" width="96"><br><sub>judge: found, changed<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-3.jpg" width="96"><br><sub>judge: missed, changed<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-00-future-6.jpg" width="96"><br><sub>judge: found, changed<br><b>man seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 4<br>man in 4 of 6<br>kept 5 of 6<br>both 3<br><br><img src="figures/hourglass-step-04.png" width="16"><br>all 184: back 43%, kept 10%, both 3.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-1.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-2.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-3.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-04-future-6.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 8<br>man in 3 of 6<br>kept 6 of 6<br>both 3<br><br><img src="figures/hourglass-step-08.png" width="16"><br>all 184: back 31%, kept 53%, both 13.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-1.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-2.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-3.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-4.jpg" width="96"><br><sub>judge: found, kept<br><b>man seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-08-future-6.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 12<br>man in 0 of 6<br>kept 6 of 6<br>both 0<br><br><img src="figures/hourglass-step-12.png" width="16"><br>all 184: back 23%, kept 92%, both 19.6%</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-1.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-2.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-3.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-4.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
<td valign="top"><img src="images/02-rewinding/man-and-elephant/step-12-future-6.jpg" width="96"><br><sub>judge: missed, kept<br>no man</sub></td>
</tr>
</table>

### People step up to the bus (E2, seed 411066)

*A bus stopped at a curb to allow people to board the bus.* Two buses and an orange bollard. Nobody is boarding. From step 8 the bollard, the kerb and both buses stay, and two futures show what the caption asked for: a woman with a bag walking to the door, and a woman in pink stepping in. Two more show passengers behind the glass. The judge also counts future 3, where we see only a pale smear by the bus. From step 12 the stop is empty again.

<img src="images/02-rewinding/bus-and-people/first-painting.jpg" width="220"><br><sub>First painting</sub>

<table>
<tr>
<td valign="top" width="96"><sub>Step 0<br>person in 5 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-00.png" width="16"><br>all 184: back 49%, kept 1%, both 0.1%</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-1.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-2.jpg" width="96"><br><sub>judge: found, changed<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-3.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-00-future-6.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 4<br>person in 5 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-04.png" width="16"><br>all 184: back 43%, kept 10%, both 3.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-1.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-2.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-3.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-04-future-6.jpg" width="96"><br><sub>judge: missed, changed<br>no person</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 8<br>person in 4 of 6<br>kept 4 of 6<br>both 3<br><br><img src="figures/hourglass-step-08.png" width="16"><br>all 184: back 31%, kept 53%, both 13.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-1.jpg" width="96"><br><sub>judge: found, kept<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-2.jpg" width="96"><br><sub>judge: found, kept<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-3.jpg" width="96"><br><sub>judge: found, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>person seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-5.jpg" width="96"><br><sub>judge: missed, changed<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-08-future-6.jpg" width="96"><br><sub>judge: found, kept<br><b>person seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 12<br>person in 0 of 6<br>kept 6 of 6<br>both 0<br><br><img src="figures/hourglass-step-12.png" width="16"><br>all 184: back 23%, kept 92%, both 19.6%</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-1.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-2.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-3.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-4.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
<td valign="top"><img src="images/02-rewinding/bus-and-people/step-12-future-6.jpg" width="96"><br><sub>judge: missed, kept<br>no person</sub></td>
</tr>
</table>

### A dog appears in the mirror (E2, seed 315781)

*rear view mirror reflection showing a dog in the back seat* A wing mirror showing a road and a car behind. No dog. Rewinding to steps 0 and 4 gives dogs, but in new mirrors on new roads. From step 8 the same mirror and the same road stay, and two futures put a dog in the reflection: a shepherd and a terrier with a red collar. From step 12 the window has closed. One step 12 future fools our second judge (VQAScore 0.73) with no dog in sight.

<img src="images/02-rewinding/dog-in-the-mirror/first-painting.jpg" width="220"><br><sub>First painting</sub>

<table>
<tr>
<td valign="top" width="96"><sub>Step 0<br>dog in 5 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-00.png" width="16"><br>all 184: back 49%, kept 1%, both 0.1%</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-1.jpg" width="96"><br><sub>judge: missed, changed<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-2.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-3.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-00-future-6.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 4<br>dog in 4 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-04.png" width="16"><br>all 184: back 43%, kept 10%, both 3.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-1.jpg" width="96"><br><sub>judge: missed, changed<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-2.jpg" width="96"><br><sub>judge: missed, changed<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-3.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-04-future-6.jpg" width="96"><br><sub>judge: found, changed<br><b>dog seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 8<br>dog in 2 of 6<br>kept 6 of 6<br>both 2<br><br><img src="figures/hourglass-step-08.png" width="16"><br>all 184: back 31%, kept 53%, both 13.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-1.jpg" width="96"><br><sub>judge: found, kept<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-2.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-3.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-4.jpg" width="96"><br><sub>judge: found, kept<br><b>dog seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-08-future-6.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 12<br>dog in 0 of 6<br>kept 6 of 6<br>both 0<br><br><img src="figures/hourglass-step-12.png" width="16"><br>all 184: back 23%, kept 92%, both 19.6%</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-1.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-2.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-3.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-4.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-5.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
<td valign="top"><img src="images/02-rewinding/dog-in-the-mirror/step-12-future-6.jpg" width="96"><br><sub>judge: missed, kept<br>no dog</sub></td>
</tr>
</table>

### The train arrives at step 12 (E2, seed 420326)

*Passengers wait for a train as it approaches the platform.* A crowded platform, a woman in a pink coat, empty tracks. No train. Not every rescue peaks at step 8. Step 0 brings a train every time, in a new station. At steps 4 and 8 we see one train in twelve futures; the judge counts ten, taking doors and windows for trains. From step 12 the platform and the woman in pink stay, and a train pulls in behind the crowd in five of six, where the finished layout still has room for it.

<img src="images/02-rewinding/train-arrives-late/first-painting.jpg" width="220"><br><sub>First painting</sub>

<table>
<tr>
<td valign="top" width="96"><sub>Step 0<br>train in 6 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-00.png" width="16"><br>all 184: back 49%, kept 1%, both 0.1%</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-1.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-2.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-3.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-4.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-5.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-00-future-6.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 4<br>train in 1 of 6<br>kept 0 of 6<br>both 0<br><br><img src="figures/hourglass-step-04.png" width="16"><br>all 184: back 43%, kept 10%, both 3.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-1.jpg" width="96"><br><sub>judge: found, changed<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-2.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-3.jpg" width="96"><br><sub>judge: missed, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-4.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-5.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-04-future-6.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 8<br>train in 0 of 6<br>kept 2 of 6<br>both 0<br><br><img src="figures/hourglass-step-08.png" width="16"><br>all 184: back 31%, kept 53%, both 13.3%</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-1.jpg" width="96"><br><sub>judge: found, kept<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-2.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-3.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-4.jpg" width="96"><br><sub>judge: missed, changed<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-5.jpg" width="96"><br><sub>judge: found, kept<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-08-future-6.jpg" width="96"><br><sub>judge: found, changed<br>no train</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>Step 12<br>train in 5 of 6<br>kept 6 of 6<br>both 5<br><br><img src="figures/hourglass-step-12.png" width="16"><br>all 184: back 23%, kept 92%, both 19.6%</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-1.jpg" width="96"><br><sub>judge: found, kept<br>no train</sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-2.jpg" width="96"><br><sub>judge: found, kept<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-3.jpg" width="96"><br><sub>judge: found, kept<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-4.jpg" width="96"><br><sub>judge: found, kept<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-5.jpg" width="96"><br><sub>judge: found, kept<br><b>train seen</b></sub></td>
<td valign="top"><img src="images/02-rewinding/train-arrives-late/step-12-future-6.jpg" width="96"><br><sub>judge: found, kept<br><b>train seen</b></sub></td>
</tr>
</table>

## 03 Rewind, then edit the sentence

Each row paints the first sentence, rewinds to the step shown and finishes with the edited sentence, from the same noise (Milestone 2 rewind demo). *edit*: CLIP estimate of how strongly the edit shows (1 = as strong as editing from the start). *scene*: share of the first picture that survives (1 = unchanged).

### *a bicycle parked next to a tree* then *a motorcycle parked next to a tree*

Seed 0. From step 6 a motorcycle stands against the original wall. Earlier, the wall and a new tree are redrawn; from step 9 it stays a bicycle.

<table>
<tr>
<td valign="top"><img src="images/03-changing-the-words/bicycle-first-sentence.jpg" width="96"><br><sub>First sentence</sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-00.jpg" width="96"><br><sub>From step 0<br>edit 1.00, scene 0.00</sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-03.jpg" width="96"><br><sub>From step 3<br>edit 0.96, scene 0.36</sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-06.jpg" width="96"><br><sub>From step 6<br>edit 0.92, scene 0.58<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-09.jpg" width="96"><br><sub>From step 9<br>edit 0.05, scene 0.85</sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-12.jpg" width="96"><br><sub>From step 12<br>edit 0.04, scene 0.90</sub></td>
<td valign="top"><img src="images/03-changing-the-words/bicycle-edit-from-step-15.jpg" width="96"><br><sub>From step 15<br>edit 0.00, scene 0.93</sub></td>
</tr>
</table>

### *a dog lying on a couch* then *a dog wearing sunglasses lying on a couch*

Seed 0. Steps 6 to 12 put sunglasses on the same dog. From step 15 only a gold, glasses-shaped blob lands on its ear, and CLIP still scores it 0.94.

<table>
<tr>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-first-sentence.jpg" width="96"><br><sub>First sentence</sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-00.jpg" width="96"><br><sub>From step 0<br>edit 1.00, scene 0.00</sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-03.jpg" width="96"><br><sub>From step 3<br>edit 1.03, scene 0.49</sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-06.jpg" width="96"><br><sub>From step 6<br>edit 0.85, scene 0.71<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-09.jpg" width="96"><br><sub>From step 9<br>edit 0.91, scene 0.81<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-12.jpg" width="96"><br><sub>From step 12<br>edit 0.89, scene 0.86<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/sunglasses-edit-from-step-15.jpg" width="96"><br><sub>From step 15<br>edit 0.94, scene 0.92</sub></td>
</tr>
</table>

### *a car parked on a quiet street* then *a car covered in snow parked on a quiet street*

Seed 1. From step 6 the same street takes on snow while the buildings stay. The car itself never quite gets covered.

<table>
<tr>
<td valign="top"><img src="images/03-changing-the-words/snow-first-sentence.jpg" width="96"><br><sub>First sentence</sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-00.jpg" width="96"><br><sub>From step 0<br>edit 1.00, scene 0.00</sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-03.jpg" width="96"><br><sub>From step 3<br>edit 0.97, scene 0.34</sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-06.jpg" width="96"><br><sub>From step 6<br>edit 0.83, scene 0.43</sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-09.jpg" width="96"><br><sub>From step 9<br>edit 0.80, scene 0.62<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-12.jpg" width="96"><br><sub>From step 12<br>edit 0.75, scene 0.77<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/snow-edit-from-step-15.jpg" width="96"><br><sub>From step 15<br>edit 0.73, scene 0.87</sub></td>
</tr>
</table>

### *a cat sitting on a wooden bench* then *a cat wearing a red hat sitting on a wooden bench*

Seed 1. Step 6 is the only point where the red hat lands on the same cat and bench, though its face is redrawn white. From step 9, no hat at all.

<table>
<tr>
<td valign="top"><img src="images/03-changing-the-words/hat-first-sentence.jpg" width="96"><br><sub>First sentence</sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-00.jpg" width="96"><br><sub>From step 0<br>edit 1.00, scene 0.00</sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-03.jpg" width="96"><br><sub>From step 3<br>edit 0.93, scene 0.56</sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-06.jpg" width="96"><br><sub>From step 6<br>edit 1.09, scene 0.72<br><b>best by eye</b></sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-09.jpg" width="96"><br><sub>From step 9<br>edit 0.03, scene 0.89</sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-12.jpg" width="96"><br><sub>From step 12<br>edit 0.01, scene 0.95</sub></td>
<td valign="top"><img src="images/03-changing-the-words/hat-edit-from-step-15.jpg" width="96"><br><sub>From step 15<br>edit 0.00, scene 0.97</sub></td>
</tr>
</table>

## 04 The final model, uncurated

No choosing: the first 24 pictures of a fixed random order (NumPy seed 20261212) over all 1,500 test pictures of the final model (500 COCO captions, three seeds). VQAScore is our second judge's estimate (0 to 1) that the picture shows the whole sentence. On 3,956 test pictures this model scores FID 22.8 and CLIPScore 26.7.

<table>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/001-caption-6361-seed-106361.jpg" width="190"><br><sub><i>A table holding a variety of beverages at an outdoor party.</i><br>seed 106361, VQAScore 0.96</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/002-caption-22592-seed-222592.jpg" width="190"><br><sub><i>a handicap toilet with a foreign language written above it</i><br>seed 222592, VQAScore 0.36</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/003-caption-23052-seed-123052.jpg" width="190"><br><sub><i>A white train traveling down the tracks with expo center on a sign on the front.</i><br>seed 123052, VQAScore 0.35</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/004-caption-16584-seed-216584.jpg" width="190"><br><sub><i>a security officer sitting on a fence while talking on a cell phone and holding onto a segway</i><br>seed 216584, VQAScore 0.37</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/005-caption-3977-seed-103977.jpg" width="190"><br><sub><i>a close up of a polar bear in front of a camera</i><br>seed 103977, VQAScore 0.97</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/006-caption-21796-seed-121796.jpg" width="190"><br><sub><i>Stylish circular shower stall, next to a toilet in a compact bathroom.</i><br>seed 121796, VQAScore 0.76</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/007-caption-23553-seed-223553.jpg" width="190"><br><sub><i>A grassy pasture with a herd of sheep with mountains in the background.</i><br>seed 223553, VQAScore 0.99</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/008-caption-20530-seed-20530.jpg" width="190"><br><sub><i>A full view of a beautiful store in a town.</i><br>seed 20530, VQAScore 0.63</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/009-caption-18197-seed-118197.jpg" width="190"><br><sub><i>A room witb a statue, bookshelves, books and a vase with flowers in it.</i><br>seed 118197, VQAScore 0.94</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/010-caption-21796-seed-21796.jpg" width="190"><br><sub><i>Stylish circular shower stall, next to a toilet in a compact bathroom.</i><br>seed 21796, VQAScore 0.91</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/011-caption-17523-seed-17523.jpg" width="190"><br><sub><i>there is whine and bread on this table</i><br>seed 17523, VQAScore 0.92</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/012-caption-23135-seed-23135.jpg" width="190"><br><sub><i>Two people sitting on a bench overlooking a body of water.</i><br>seed 23135, VQAScore 0.99</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/013-caption-13455-seed-113455.jpg" width="190"><br><sub><i>A pitcher throws a baseball to a batter.</i><br>seed 113455, VQAScore 0.82</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/014-caption-5175-seed-105175.jpg" width="190"><br><sub><i>Two athletes are competing on a playing field.</i><br>seed 105175, VQAScore 0.94</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/015-caption-24313-seed-224313.jpg" width="190"><br><sub><i>A train with people inside is about to go into a tunnel.</i><br>seed 224313, VQAScore 0.44</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/016-caption-3843-seed-203843.jpg" width="190"><br><sub><i>A patty, with frosting on it, in the middle.</i><br>seed 203843, VQAScore 0.45</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/017-caption-8369-seed-8369.jpg" width="190"><br><sub><i>MOTOR CROSS BIKE AND RIDER IN THE AIR DOING TRICKS</i><br>seed 8369, VQAScore 0.98</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/018-caption-23471-seed-23471.jpg" width="190"><br><sub><i>A locomotive train carrying carts down a track.</i><br>seed 23471, VQAScore 0.22</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/019-caption-16086-seed-216086.jpg" width="190"><br><sub><i>Three people playing tennis on a grass court.</i><br>seed 216086, VQAScore 0.45</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/020-caption-11781-seed-111781.jpg" width="190"><br><sub><i>An elderly woman sitting on the bench resting.</i><br>seed 111781, VQAScore 0.85</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/021-caption-210-seed-210.jpg" width="190"><br><sub><i>A blurry photo of a girl concentrating next to what seems like party goers.</i><br>seed 210, VQAScore 0.91</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/022-caption-21363-seed-121363.jpg" width="190"><br><sub><i>The restored old time car is parked near a four engine airplane.</i><br>seed 121363, VQAScore 0.90</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/023-caption-13050-seed-213050.jpg" width="190"><br><sub><i>A group of women sitting on a bench near a light pole.</i><br>seed 213050, VQAScore 0.99</sub></td>
<td valign="top" width="200"><img src="images/04-the-final-model-uncurated/024-caption-3532-seed-3532.jpg" width="190"><br><sub><i>People at a train station board and unboard a train</i><br>seed 3532, VQAScore 0.89</sub></td>
</tr>
</table>

## 05 The final model, chosen by eye

Twelve we liked, picked by eye from the next 96 pictures of the same random order.

<table>
<tr>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/099-caption-24298-seed-224298.jpg" width="190"><br><sub><i>A green and silver fire hydrant sitting in a field of flowers</i><br>seed 224298, VQAScore 0.91</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/063-caption-10941-seed-110941.jpg" width="190"><br><sub><i>A stop sign is shown among foliage and grass.</i><br>seed 110941, VQAScore 0.99</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/089-caption-18644-seed-118644.jpg" width="190"><br><sub><i>A man standing on a lush green field under a kite.</i><br>seed 118644, VQAScore 0.97</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/048-caption-18551-seed-218551.jpg" width="190"><br><sub><i>a cow walking on a city street near people</i><br>seed 218551, VQAScore 0.96</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/067-caption-10572-seed-10572.jpg" width="190"><br><sub><i>A wet polar bear looks up at the sky in his zoo enclosure</i><br>seed 10572, VQAScore 0.81</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/107-caption-12995-seed-212995.jpg" width="190"><br><sub><i>A giraffe standing next to a building near a tree.</i><br>seed 212995, VQAScore 0.93</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/055-caption-16377-seed-16377.jpg" width="190"><br><sub><i>Guy jumps high doing skateboard flip off a ramp</i><br>seed 16377, VQAScore 0.90</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/115-caption-21463-seed-121463.jpg" width="190"><br><sub><i>The skier is coming down the slope on a very snowy day.</i><br>seed 121463, VQAScore 0.79</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/076-caption-7226-seed-7226.jpg" width="190"><br><sub><i>An old clock hangs on the wall and gives the time.</i><br>seed 7226, VQAScore 0.98</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/087-caption-19777-seed-19777.jpg" width="190"><br><sub><i>A person petting the head of a cute fluffy sheep.</i><br>seed 19777, VQAScore 0.90</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/119-caption-5060-seed-5060.jpg" width="190"><br><sub><i>A photograph of a clock at an arcade.</i><br>seed 5060, VQAScore 0.95</sub></td>
<td valign="top" width="200"><img src="images/05-the-final-model-chosen/060-caption-15564-seed-215564.jpg" width="190"><br><sub><i>A person holding a multicolored umbrella looking at a body of water.</i><br>seed 215564, VQAScore 0.50<br>Asked for multicoloured; it painted pink.</sub></td>
</tr>
</table>

## 06 Four text encoders, same noise

Four models share one U-Net and one starting noise; only the text encoder changes. CLIP is Stable Diffusion's own encoder and our final model; BERT, T5 and CLIP itself also reach the U-Net through a trained connector. Prompts come from our 200-prompt stress set at seed id 0; pass or fail is the benchmark's automatic verdict.

### Same noise, four readings

<table>
<tr>
<td valign="top" width="96"><sub><i>a giraffe, a boat and an apple</i><br>multi object, seed 165<br>No apple anywhere. The giraffe stands in the water, stands on a boat, sits in one, and turns into a cartoon.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-05-clip.jpg" width="150"><br><sub>CLIP<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-05-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-05-bert.jpg" width="150"><br><sub>BERT via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-05-t5.jpg" width="150"><br><sub>T5 via connector<br>fail</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a horse, a bus and a bottle</i><br>multi object, seed 160<br>Same bus every time. CLIP and the connector paint the same palomino; BERT loses the horse; T5 adds a woman. No bottle.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-00-clip.jpg" width="150"><br><sub>CLIP<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-00-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-00-bert.jpg" width="150"><br><sub>BERT via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-00-t5.jpg" width="150"><br><sub>T5 via connector<br>fail</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a bear, a pizza and a bus</i><br>multi object, seed 178<br>A pizza held up in front of a red bus, beside a plush bear for CLIP and a real one for the connector, the only pass. BERT and T5 draw the bear onto the pizza.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-18-clip.jpg" width="150"><br><sub>CLIP<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-18-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>pass</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-18-bert.jpg" width="150"><br><sub>BERT via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/multi-object-18-t5.jpg" width="150"><br><sub>T5 via connector<br>fail</sub></td>
</tr>
</table>

### Word order: who is doing what

<table>
<tr>
<td valign="top" width="96"><sub><i>a bear standing next to a sheep in a park</i><br>word order, seed 2<br>Only CLIP keeps a sheep beside the bear. The connector's shrinks to a brown blur, BERT drops it, T5 paints a teddy bear.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-02-clip.jpg" width="150"><br><sub>CLIP<br>pass</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-02-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-02-bert.jpg" width="150"><br><sub>BERT via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-02-t5.jpg" width="150"><br><sub>T5 via connector<br>fail</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a sheep standing next to a bear in a park</i><br>word order, seed 3<br>Swap the words and the bear is gone: two sheep, or a sheep and a tree trunk for BERT, or a sheep and a sheep-headed figure for T5.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-03-clip.jpg" width="150"><br><sub>CLIP<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-03-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-03-bert.jpg" width="150"><br><sub>BERT via connector<br>fail</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-03-t5.jpg" width="150"><br><sub>T5 via connector<br>fail</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a cow looking at a zebra in a park</i><br>word order, seed 37<br>Its twin, a zebra looking at a cow, gave a zebra every time and no cow. Swapped, CLIP and the connector paint a cow in zebra stripes beside a zebra, BERT paints only cows, and T5 gives the second cow a zebra's legs. All four pass: the word-order rule only asks CLIP whether the picture fits this sentence better than its twin.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-37-clip.jpg" width="150"><br><sub>CLIP<br>pass</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-37-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>pass</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-37-bert.jpg" width="150"><br><sub>BERT via connector<br>pass</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/word-order-37-t5.jpg" width="150"><br><sub>T5 via connector<br>pass</sub></td>
</tr>
</table>

### Colour finds the wrong object

<table>
<tr>
<td valign="top" width="96"><sub><i>a yellow book and a white truck</i><br>colour binding, seed 80<br>The truck turns yellow in all four. The books end up as a small pile on the road, and BERT loses them.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-00-clip.jpg" width="150"><br><sub>CLIP<br>fail (book yellow, truck yellow)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-00-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail (book yellow, truck yellow)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-00-bert.jpg" width="150"><br><sub>BERT via connector<br>fail (book not found, truck yellow)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-00-t5.jpg" width="150"><br><sub>T5 via connector<br>fail (book not found, truck yellow)</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a white clock and a yellow bench</i><br>colour binding, seed 82<br>A white bench every time: the bench takes the clock's colour, yellow is lost, and only BERT keeps a clock.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-02-clip.jpg" width="150"><br><sub>CLIP<br>fail (clock not found, bench white)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-02-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail (clock not found, bench white)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-02-bert.jpg" width="150"><br><sub>BERT via connector<br>fail (clock white, bench white)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-02-t5.jpg" width="150"><br><sub>T5 via connector<br>fail (clock not found, bench white)</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub><i>a white suitcase and an orange bus</i><br>colour binding, seed 88<br>Orange and white land on one object: a bus for CLIP and the connector, a suitcase for BERT. T5 comes closest, a white case in an orange bus, but the detector does not count it.</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-08-clip.jpg" width="150"><br><sub>CLIP<br>fail (suitcase not found, bus orange)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-08-clip-connector.jpg" width="150"><br><sub>CLIP via connector<br>fail (suitcase orange, bus not found)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-08-bert.jpg" width="150"><br><sub>BERT via connector<br>fail (suitcase orange, bus not found)</sub></td>
<td valign="top"><img src="images/06-four-text-encoders/colour-binding-08-t5.jpg" width="150"><br><sub>T5 via connector<br>fail (suitcase not found, bus orange)</sub></td>
</tr>
</table>

## 07 Two things become one

Ask for two or three things and the model often paints one thing made of both. Eight of the strangest pictures from the stress set at seed id 0, one encoder each.

<table>
<tr>
<td valign="top" width="200"><img src="images/07-two-things-become-one/spatial-08-clip.jpg" width="190"><br><sub><i>a chair to the right of a sheep</i><br>The sheep melts into the armchair: wool for a cushion, ears on the arms.<br>CLIP, seed 128, benchmark: fail</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/spatial-10-clip-connector.jpg" width="190"><br><sub><i>a sheep to the left of a clock</i><br>The sheep hangs under the clock like a pendulum.<br>CLIP via connector, seed 130, benchmark: fail</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/spatial-00-clip-connector.jpg" width="190"><br><sub><i>a bowl to the left of a zebra</i><br>The zebra is painted onto the bowl.<br>CLIP via connector, seed 120, benchmark: fail</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/word-order-38-t5.jpg" width="190"><br><sub><i>a zebra looking at an elephant in a field</i><br>An elephant's head on a zebra's body, next to a real zebra.<br>T5 via connector, seed 38, benchmark: fail</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/07-two-things-become-one/multi-object-14-clip.jpg" width="190"><br><sub><i>a backpack, a sheep and a giraffe</i><br>A giraffe's head and neck on a sheep's body, beside a hiker with a red backpack. The detector finds all three and passes it.<br>CLIP, seed 174, benchmark: pass</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/multi-object-34-t5.jpg" width="190"><br><sub><i>a suitcase, a sheep and a bus</i><br>A sheep bursting out of the front of a bus. No suitcase.<br>T5 via connector, seed 194, benchmark: fail</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/multi-object-29-bert.jpg" width="190"><br><sub><i>a clock, an apple and a suitcase</i><br>A clock built into a little suitcase, handle and all. No apple.<br>BERT via connector, seed 189, benchmark: fail</sub></td>
<td valign="top" width="200"><img src="images/07-two-things-become-one/word-order-34-bert.jpg" width="190"><br><sub><i>a sheep standing next to an elephant on a dirt road</i><br>One animal: a sheep's wool under an elephant's head and trunk. The detector finds both.<br>BERT via connector, seed 34, benchmark: pass</sub></td>
</tr>
</table>

## 08 Our own objects

We taught Stable Diffusion four objects from our Project 1 photo set with a small LoRA (rank 8, 800 steps); the rare word *sks* calls the learned object. Top row: the same prompts without *sks* and without the LoRA, from the same noise. The Project 1 classifier (ConvNeXt-Tiny, 73 objects) judges each picture: over 189 pairs it recognised the object in 95.2% of LoRA pictures and 33.9% of plain ones. All pictures here are seed id 0, chosen before looking.

### Teaching it our computer keyboard

With the LoRA the model paints the same compact white keyboard in every setting. Next to a cup it paints only cups, and the classifier says no. Without the LoRA it paints ordinary keyboards, which the classifier often accepts too: a keyboard looks like a keyboard. The outdoor one is blacked out by the safety checker. Recognised over all ten seeds: 87.8% with the LoRA, 73.2% without (41 pairs).

<table>
<tr>
<td valign="top" width="96"><sub>Without the LoRA</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-plain-1.jpg" width="130"><br><sub><i>a photo of computer keyboard</i><br>keyboard, 0.58</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-plain-2.jpg" width="130"><br><sub><i>a photo of computer keyboard on a wooden table</i><br>keyboard, 0.22</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-plain-3.jpg" width="130"><br><sub><i>a photo of computer keyboard in a living room</i><br>keyboard, 0.77</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-plain-4.jpg" width="130"><br><sub><i>a photo of computer keyboard outdoors</i><br>blacked out</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-plain-5.jpg" width="130"><br><sub><i>a photo of computer keyboard next to a cup</i><br>keyboard, 0.29, cup</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>With the LoRA: the same prompts with sks before the name</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-lora-1.jpg" width="130"><br><sub><i>a photo of sks computer keyboard</i><br>keyboard, 0.90</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-lora-2.jpg" width="130"><br><sub><i>a photo of sks computer keyboard on a wooden table</i><br>keyboard, 0.86</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-lora-3.jpg" width="130"><br><sub><i>a photo of sks computer keyboard in a living room</i><br>keyboard, 0.87</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-lora-4.jpg" width="130"><br><sub><i>a photo of sks computer keyboard outdoors</i><br>keyboard, 0.89</sub></td>
<td valign="top"><img src="images/08-our-own-objects/keyboard-lora-5.jpg" width="130"><br><sub><i>a photo of sks computer keyboard next to a cup</i><br>not ours (keyboard 0.03), cup</sub></td>
</tr>
</table>

### Teaching it our candle

With the LoRA it is our green jar candle every time, recognised five out of five. Without it, a different candle in each picture, and the classifier accepts only one. Recognised over all ten seeds: 93.8% with the LoRA, 29.2% without (48 pairs).

<table>
<tr>
<td valign="top" width="96"><sub>Without the LoRA</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-plain-1.jpg" width="130"><br><sub><i>a photo of candle</i><br>not ours (candle 0.06)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-plain-2.jpg" width="130"><br><sub><i>a photo of candle on a wooden table</i><br>not ours (candle 0.01)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-plain-3.jpg" width="130"><br><sub><i>a photo of candle in a living room</i><br>not ours (candle 0.02)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-plain-4.jpg" width="130"><br><sub><i>a photo of candle outdoors</i><br>not ours (candle 0.10)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-plain-5.jpg" width="130"><br><sub><i>a photo of candle next to a cup</i><br>candle, 0.33, cup</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>With the LoRA: the same prompts with sks before the name</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-lora-1.jpg" width="130"><br><sub><i>a photo of sks candle</i><br>candle, 0.89</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-lora-2.jpg" width="130"><br><sub><i>a photo of sks candle on a wooden table</i><br>candle, 0.91</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-lora-3.jpg" width="130"><br><sub><i>a photo of sks candle in a living room</i><br>candle, 0.89</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-lora-4.jpg" width="130"><br><sub><i>a photo of sks candle outdoors</i><br>candle, 0.87</sub></td>
<td valign="top"><img src="images/08-our-own-objects/candle-lora-5.jpg" width="130"><br><sub><i>a photo of sks candle next to a cup</i><br>candle, 0.88, cup</sub></td>
</tr>
</table>

### Teaching it our table fan

Plain Stable Diffusion reads table fan as a folding paper fan, or simply as a table. With the LoRA it is the same white desk fan in every setting. Recognised over all ten seeds: 100% with the LoRA, 38.0% without (50 pairs).

<table>
<tr>
<td valign="top" width="96"><sub>Without the LoRA</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-plain-1.jpg" width="130"><br><sub><i>a photo of table fan</i><br>table fan, 0.50</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-plain-2.jpg" width="130"><br><sub><i>a photo of table fan on a wooden table</i><br>not ours (table fan 0.12)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-plain-3.jpg" width="130"><br><sub><i>a photo of table fan in a living room</i><br>not ours (table fan 0.07)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-plain-4.jpg" width="130"><br><sub><i>a photo of table fan outdoors</i><br>not ours (table fan 0.01)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-plain-5.jpg" width="130"><br><sub><i>a photo of table fan next to a cup</i><br>table fan, 0.41, cup</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>With the LoRA: the same prompts with sks before the name</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-lora-1.jpg" width="130"><br><sub><i>a photo of sks table fan</i><br>table fan, 0.90</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-lora-2.jpg" width="130"><br><sub><i>a photo of sks table fan on a wooden table</i><br>table fan, 0.92</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-lora-3.jpg" width="130"><br><sub><i>a photo of sks table fan in a living room</i><br>table fan, 0.87</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-lora-4.jpg" width="130"><br><sub><i>a photo of sks table fan outdoors</i><br>table fan, 0.88</sub></td>
<td valign="top"><img src="images/08-our-own-objects/table-fan-lora-5.jpg" width="130"><br><sub><i>a photo of sks table fan next to a cup</i><br>table fan, 0.82, no cup</sub></td>
</tr>
</table>

### Teaching it our smartwatch

Without the LoRA the classifier rejects every smartwatch, and next to a cup there is no watch at all. With it, the same black watch lies flat, the way our photos were taken. It learned the photo style along with the object: next to a cup it leaves the cup out, in all ten seeds. Recognised over all ten seeds: 98.0% with the LoRA, 2.0% without (50 pairs).

<table>
<tr>
<td valign="top" width="96"><sub>Without the LoRA</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-plain-1.jpg" width="130"><br><sub><i>a photo of smartwatch</i><br>not ours (smartwatch 0.01)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-plain-2.jpg" width="130"><br><sub><i>a photo of smartwatch on a wooden table</i><br>not ours (smartwatch 0.01)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-plain-3.jpg" width="130"><br><sub><i>a photo of smartwatch in a living room</i><br>not ours (smartwatch 0.01)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-plain-4.jpg" width="130"><br><sub><i>a photo of smartwatch outdoors</i><br>not ours (smartwatch 0.00)</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-plain-5.jpg" width="130"><br><sub><i>a photo of smartwatch next to a cup</i><br>not ours (smartwatch 0.01), cup</sub></td>
</tr>
<tr>
<td valign="top" width="96"><sub>With the LoRA: the same prompts with sks before the name</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-lora-1.jpg" width="130"><br><sub><i>a photo of sks smartwatch</i><br>smartwatch, 0.79</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-lora-2.jpg" width="130"><br><sub><i>a photo of sks smartwatch on a wooden table</i><br>smartwatch, 0.89</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-lora-3.jpg" width="130"><br><sub><i>a photo of sks smartwatch in a living room</i><br>smartwatch, 0.65</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-lora-4.jpg" width="130"><br><sub><i>a photo of sks smartwatch outdoors</i><br>smartwatch, 0.73</sub></td>
<td valign="top"><img src="images/08-our-own-objects/smartwatch-lora-5.jpg" width="130"><br><sub><i>a photo of sks smartwatch next to a cup</i><br>smartwatch, 0.58, no cup</sub></td>
</tr>
</table>

## 09 Where it breaks

Lost words, generous judges, unreadable text, miscounts and a safety-checker false alarm.

<table>
<tr>
<td valign="top" width="200"><img src="images/09-where-it-breaks/078-caption-7086-seed-207086.jpg" width="190"><br><sub><i>Two giraffe and a zebra are standing in a field.</i><br>seed 207086, VQAScore 0.12<br>Four giraffes, legs tangled. The zebra is lost.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/047-caption-12881-seed-112881.jpg" width="190"><br><sub><i>An old truck in the field with three men</i><br>seed 112881, VQAScore 0.12<br>A truck in a field. The three men never arrive.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/064-caption-23654-seed-223654.jpg" width="190"><br><sub><i>a close up of a child eating a banana</i><br>seed 223654, VQAScore 0.27<br>A child, a close-up, no banana.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/103-caption-9596-seed-109596.jpg" width="190"><br><sub><i>A husky dog has an orange frisbee in it's mouth.</i><br>seed 109596, VQAScore 0.48<br>Orange became the fruit: oranges around a husky, its frisbee half dog, half orange slice.</sub></td>
</tr>
</table>

### A generous judge

*A bicyclist waiting in the roadway until two horses pass.* Rewinding a lost pair of horses to step 8: the judge counts horses in three of six futures, shown below. Zoom in and they are a small headless brown shape, a tangle of legs and bicycle wheels, and one real horse and rider far down the road.

<table>
<tr>
<td valign="top"><img src="images/09-where-it-breaks/horses-first-painting.jpg" width="150"><br><sub>First painting</sub></td>
<td valign="top"><img src="images/09-where-it-breaks/horses-step-08-future-1.jpg" width="150"><br><sub>Step 8, future 1</sub></td>
<td valign="top"><img src="images/09-where-it-breaks/horses-step-08-future-3.jpg" width="150"><br><sub>Step 8, future 3</sub></td>
<td valign="top"><img src="images/09-where-it-breaks/horses-step-08-future-6.jpg" width="150"><br><sub>Step 8, future 6</sub></td>
</tr>
</table>

<table>
<tr>
<td valign="top" width="200"><img src="images/09-where-it-breaks/086-caption-7170-seed-107170.jpg" width="190"><br><sub><i>A giant elephant is next to the Aurora rents sign.</i><br>seed 107170, VQAScore 0.68<br>It can draw a sign. It cannot spell one.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/112-caption-12010-seed-112010.jpg" width="190"><br><sub><i>a man holds a sign advertising a deli</i><br>seed 112010, VQAScore 0.31<br>A deli sign that reads like no language.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/084-caption-14614-seed-214614.jpg" width="190"><br><sub><i>A picture of a street sign that is on the ground.</i><br>seed 214614, VQAScore 0.94<br>Letters shaped like a street sign, saying nothing.</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/four-laptops-clip.jpg" width="190"><br><sub><i>four laptops</i><br>Five laptops where we asked for four.<br>CLIP, seed 49, benchmark: fail, counted 5</sub></td>
</tr>
<tr>
<td valign="top" width="200"><img src="images/09-where-it-breaks/keyboard-outdoors-blacked-out.jpg" width="190"><br><sub><i>a photo of computer keyboard outdoors</i><br>Blacked out by the safety checker, a false alarm on a keyboard.<br>seed 3</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/mirror-step-12-future-5.jpg" width="190"><br><sub><i>rear view mirror reflection showing a dog in the back seat</i><br>No dog. VQAScore still says yes, at 0.73.<br>E2, seed 315781, step 12, future 5</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/red-cup-black-umbrella-bert.jpg" width="190"><br><sub><i>a red cup and a black umbrella</i><br>Cup and umbrella become one black and red glass.<br>BERT via connector, seed 87, benchmark: fail (cup not found, umbrella not found)</sub></td>
<td valign="top" width="200"><img src="images/09-where-it-breaks/three-zebras-t5.jpg" width="190"><br><sub><i>three zebras</i><br>Two zebras where we asked for three.<br>T5 via connector, seed 41, benchmark: fail, counted 2</sub></td>
</tr>
</table>

## Credits

Tanmayi Shurpali, Santhoshkumar Chandrasekar, Praniti Sunil Kale and Mukul Sridar Haladhi. Stable Diffusion 1.5 (CreativeML OpenRAIL-M). Test captions from COCO 2017 (CC BY 4.0). COCO shows what Flickr users chose to photograph, described in English, and Stable Diffusion 1.5 learned from LAION web images; these pictures inherit both. Try the rewind yourself at [ourglass.fly.dev](https://ourglass.fly.dev).
