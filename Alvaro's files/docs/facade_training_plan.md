# Facade model: how we test and how we will train (Alvaro, 12 Nov 2026)

Plain-words plan behind Alvaro Nomad Notebook A03. All code in Python, in `Alvaro's files/3_facade/code/`.

## What we use today (no training of our own)

| Part | What | Trained by | Licence |
|---|---|---|---|
| Detector | Grounding DINO base: finds "window", "door", "balcony railing", "tree" when asked in words | IDEA-Research, on everyday images | Apache-2.0 |
| Parser (A03 test) | OneFormer Swin-L: names every pixel (sky, building, tree, ...) | SHI-Labs, on ADE20K | MIT |
| Rules | straightening, LiDAR heights, floor rule, symmetry, rhythm | written by hand (Bhavini, Alvaro) | ours |

## How we test (every change)

1. **Three fixed buildings, always the same:** Av. Diagonal 413 (Eixample, approved by Bhavini), Pl. Sortidor 4
   (narrow, analysed), Font de Canyelles 78 (post-war, trees, blue sky). Each is a building of the NOMAD app (same
   cadastral reference in the app and the Catastro).
2. **Yardstick:** Bhavini's numbers (A01). A change must leave Diagonal 413 and Sortidor 4 as they are, unless it is
   meant to change them; then the notebook says what moved and why.
3. **Questions per building:** where is the top of the facade (roofline)? what is hidden by nature? which windows,
   doors, balconies? does the grid (columns x floors) repeat? what does the rhythm predict behind the trees?
4. **Checks before trusting a reading:** same building as the app; the photo covers the street front; the scale
   across (Catastro width) and up (LiDAR height) agree within 3 %; LiDAR height vs the app's estimate.

## How we would train (not started; each step needs Alvaro's go-ahead)

1. **Labels.** About 100-300 Barcelona facades, labelled per pixel: wall, window, door, balcony, shop, cornice, sky,
   nature. NOMAD pre-labels each one with today's method + the parser; a person only corrects.
2. **Start from a trained model, never from zero ("fine-tuning").** OneFormer (MIT) already knows sky, buildings
   and trees; we teach it the facade parts it does not know (window, balcony, cornice, shop) on our labels.
3. **Split.** Most facades to learn from, some kept apart to test; the three test buildings are never learned from.
4. **Train on this PC** (RTX 5080, `.venv-gpu`), in Python with Hugging Face transformers; minutes to hours.
5. **Measure.** On the kept-apart facades: how many openings found and missed, the roofline error in metres, and the
   rhythm prediction behind nature (hide a window by hand, see if it is predicted).
6. **Rhythm stays rules, for now.** The repetition (one window size per floor type, columns floor to floor, symmetry
   as a test) is architecture we can write down; a model could learn it later from many facades.

## Licence questions to settle with the team first

- Public facade datasets (CMP, eTRIMS, ECP, ZAHA ...): each has its own licence (often research only): check one by one.
- Our labels would be drawn on Catastro photos (private use only): a model trained on them should stay on this PC
  until the team decides otherwise, and `docs/LICENCES.md` says so.
