"""NOMAD - the facade pipeline in one diagram: every source (with its licence), the input script, the five steps of
facade.py with their functions, the files each step writes, and where the results go (Alvaro, notebook A23).

Run from the repo root:
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/pipeline_diagram.py"
Out: Alvaro's files/lab_book/figures/facade_pipeline.png (and .pdf). Only names, files and functions: no photo.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FIG = MINE / "lab_book" / "figures"
PAPER = "#F7F6F2"
INK = "#1F2328"
MUTED = "#5B6470"

# what each colour means (fill, edge)
KIND = {
    "open": ("#E3EEF9", "#2F6DB5"),       # open data, with a licence that allows publishing transformed results
    "private": ("#FBE4E1", "#C0392B"),    # private use only: stays on this computer
    "person": ("#FFF1D6", "#C98A0B"),     # checked by a person (Alvaro)
    "model": ("#EEE6F7", "#7A4FB0"),      # models and libraries
    "code": ("#E7F3EA", "#2E7D4F"),       # NOMAD's own Python code
    "out": ("#FFFFFF", "#6B7280"),        # files NOMAD writes
    "no": ("#F1F1F1", "#9AA0A6"),         # not used
}

COLS = [  # (x of the column's left edge, width, title)
    (0.2, 4.6, "1  SOURCES"),
    (5.3, 4.4, "2  INPUTS  ·  3_facade/code/inputs.py"),
    (10.2, 6.4, "3  THE METHOD  ·  3_facade/code/facade.py"),
    (17.1, 4.5, "4  OUTPUTS  ·  3_facade/output/<ref>/"),
    (22.1, 4.7, "5  WHERE IT GOES"),
]


LINE, TOP_PAD, BOTTOM_PAD, GAP = 0.33, 0.62, 0.22, 0.28
cursor = {}                                                 # each column's next free height


def box(ax, col, kind, title, lines, size=7.4, gap=GAP):
    """a box at the top of its column's free space, as tall as its text; returns (x0, y_mid, x1, y_top, y_bottom)"""
    x, w, _ = COLS[col]
    y = cursor.get(col, 15.1)
    h = TOP_PAD + LINE * len(lines) + BOTTOM_PAD - 0.1
    fc, ec = KIND[kind]
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.3))
    ax.text(x + 0.14, y - 0.2, title, fontsize=size + 1.1, fontweight="bold", color=INK, va="top")
    for i, line in enumerate(lines):
        mono = "->" in line or line.strip().startswith(("input/", "data/", "A.ES", "output/"))
        ax.text(x + 0.14, y - TOP_PAD - i * LINE, line, fontsize=size, color=MUTED if line.startswith("  ") else INK,
                va="top", family="DejaVu Sans Mono" if mono else None)
    cursor[col] = y - h - gap
    return (x, y - h / 2, x + w, y, y - h)


def arrow(ax, a, b, colour="#8A8F98", rad=0.0):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.1, shrinkA=2, shrinkB=2,
                                                    connectionstyle="arc3,rad=%s" % rad))


def main():
    fig, ax = plt.subplots(figsize=(27, 20.5), dpi=110)    # tall enough for the longest column and the legend
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    ax.set_xlim(0, 27)
    ax.set_ylim(-3.5, 17)
    ax.axis("off")
    ax.text(0.2, 16.75, "NOMAD · the facade pipeline (Alvaro's files, 22 Nov 2026)", fontsize=20, fontweight="bold", color=INK, va="top")
    ax.text(0.2, 16.2, "From a building's Catastro reference to a measured facade on NOMAD's 3D model. Python 3.12 on "
            "this computer, GPU environment .venv-gpu (tools/requirements_gpu.txt). Run from the repo root.",
            fontsize=10.5, color=MUTED, va="top")
    for x, w, t in COLS:
        ax.text(x, 15.55, t, fontsize=11.5, fontweight="bold", color=INK, va="top")

    # ---- 1 sources -----------------------------------------------------------------------------------------------
    s_insp = box(ax, 0, "open", "Catastro · INSPIRE buildings", [
        "A.ES.SDGC.BU.08900.zip (Barcelona)", "footprints, parts, floors, use, dwellings",
        "  cite Dirección General del Catastro"])
    s_photo = box(ax, 0, "private", "Catastro · facade photo", [
        "OVCFotoFachada (one 1024x768 JPEG)", "PRIVATE USE ONLY: never shared",
        "  only the transformed result is published"])
    s_addr = box(ax, 0, "open", "Catastro · address", [
        "Consulta_DNPRC (street and number)", "  cite Dirección General del Catastro"])
    s_lidar = box(ax, 0, "open", "ICGC · Territorial LiDAR v3r1", [
        "2021-2023 point clouds, 1 km tiles", "CC BY 4.0", "  heights, pavement, balconies"])
    s_app = box(ax, 0, "open", "NOMAD app data (team)", [
        "premises.json (empty premises)", "data/city/t_*.json (3D city)",
        "  Bhavini's files/app/data"])
    s_person = box(ax, 0, "person", "Alvaro · checked on the photo", [
        "corrections/<ref>.json (edges, doors,", "  floor types), labels/<ref>.json",
        "  (reference answers for score.py)"])
    s_model = box(ax, 0, "model", "Grounding DINO base (IDEA-Research)", [
        "open-vocabulary detector, Apache-2.0", "transformers 4.57.6 (MUST stay 4.x)",
        "PyTorch 2.11 + CUDA 12.8, RTX 5080", "  OpenCV (Apache-2.0), NumPy, Pillow"])
    box(ax, 0, "no", "Not used", [
        "Google Street View: its terms forbid", "  creating content from it (ToS 3.2.3)",
        "Mapillary (CC BY-SA 4.0): allowed, not yet"], size=7.2)

    # ---- 2 inputs.py ---------------------------------------------------------------------------------------------
    i_build = box(ax, 1, "code", "buildings()", ["-> input/catastro/buildings.json.gz", "  69 911 buildings, git-ignored"])
    i_photo = box(ax, 1, "private", "photo(ref)", ["-> private/catastro_facade_photos/", "  <ref>.jpg + access date"])
    i_addr = box(ax, 1, "code", "address(ref)", ["-> input/catastro/address/<ref>.json", "  every unit's address"])
    i_lidar = box(ax, 1, "code", "lidar(ref) · tile() · points(ref)", [
        "-> input/lidar/grid/<tile>.npz", "  1 m grids: roof top, ground", "-> input/lidar/points/<ref>.npz"])
    i_corr = box(ax, 1, "person", "corrections() · labels", ["input/corrections/<ref>.json", "input/labels/<ref>.json"])
    box(ax, 1, "code", "fetch(ref)", ["runs buildings, photo, address, lidar", "  one command per building"])

    # ---- 3 facade.py -------------------------------------------------------------------------------------------------
    f1 = box(ax, 2, "code", "STEP 1  STRAIGHTEN · straighten()", [
        "segments(), vp(), undistort(): lens bend and", "perspective out, the whole width kept",
        "-> straight.jpg, straight.json, straight_mask.png"])
    f2 = box(ax, 2, "code", "STEP 2  READ · read()", [
        "building(): footprint, sides_across_notches(),", "  app_premises() / city_only() (3D city)",
        "street side: party walls out, low back sides out,", "  own LiDAR height (strip, front_heights)",
        "edges_of(), roof_rows_all(), roof_step():", "  roofline steps, edge under a tree, colour edge",
        "detect() + clean(): Grounding DINO boxes", "scales: Catastro width across, LiDAR height up",
        "floor fit (+ principal floor), refine()", "-> facade.json, check_PRIVATE.jpg, facade_photo_m.jpg"])
    f3 = box(ax, 2, "code", "STEP 3  ANALYSE · analyse()", [
        "level(), bands(): floors lined up", "floor types: pictures (ncc), same places,",
        "  balconies, continuous balcony, corrections",
        "vote per type + missed windows; structure():", "  piers, balcony doors",
        "-> inventory.json, analysis_PRIVATE.jpg"])
    f4 = box(ax, 2, "code", "STEP 4  DRAW · draw()", [
        "floors_uniform() / uniform(): ground, principal, upper",
        "from_inventory(), grid(), to_limits(), axis_windows()",
        "ground_floor(): accesses, arches, lamp posts,", "  pilasters, openings run to the wall",
        "rebuild_from_surest(), measure_edges()", "keep_proportions() (a squeezed photo)",
        "door_sizes(), doors_on_balconies(), one_height()",
        "to_3d_model(): 3D model's width and height,", "  floors as measured, scaled by one factor",
        "-> openings.json (3D + measured), elevation.png"])
    f5 = box(ax, 2, "code", "STEP 5  APPROVE · EXPORT", [
        "approve(): a person approves (3 % check, app premises)",
        "export(): approved facades only", "-> output/facades.json (frozen copies in approved/)"])

    # ---- 4 outputs -----------------------------------------------------------------------------------------------
    o_priv = box(ax, 3, "private", "Made from the photo (private)", [
        "straight.jpg, check_PRIVATE.jpg", "facade_photo_m.jpg, analysis_PRIVATE.jpg",
        "overlay_PRIVATE.jpg, sheets/*_PRIVATE.jpg", "  never on GitHub, the app or a commit"])
    o_fac = box(ax, 3, "out", "facade.json", ["front, edges (px), scales, floors,", "street slope, app tie, checks",
                                                          "  e.g. the 3 % scale check"])
    o_inv = box(ax, 3, "out", "inventory.json", ["floor types, each type's openings,", "  ground floor, floor photo match"])
    o_open = box(ax, 3, "out", "openings.json · elevation.png", [
        "the facade on NOMAD's 3D model", "  (Catastro width, model height)", "measured: the drawing on the photo",
        "  for the overlay, the score, the notebook"])
    o_chk = box(ax, 3, "code", "Checks · 3_facade/code/", [
        "overlay.py -> overlay_PRIVATE.jpg", "score.py   -> score.json (labels)", "run_batch.py, screen.py: many at once",
        "parse_test.py: parsing model (A03, no)", "  every rule tried on every building"])
    o_exp = box(ax, 3, "out", "output/facades.json", ["approved facades only (none yet:", "  website use is a team decision)"])

    # ---- 5 where it goes -------------------------------------------------------------------------------------------
    w_app = box(ax, 4, "open", "NOMAD app (Bhavini's files/app)", [
        "data/facades.json -> the 3D building view:", "  floors at their measured heights,",
        "  the street face's openings", "not wired yet: team decision"])
    w_nb = box(ax, 4, "code", "Alvaro Nomad Notebook · lab_book/", [
        "step_by_step.py: steps 0-7 per building", "elevations_sheet.py, pipeline_diagram.py",
        "make_figures.py -> figures/", "build_notebook.py -> site/index.html",
        "  experiments.json: A01-A22"])
    w_repo = box(ax, 4, "out", "GitHub · iaac-maai/nomad (private)", [
        "Alvaro's files/ (team layout):", "  3_facade/{code,input,output}, private/,", "  lab_book/, docs/, tools/",
        "git-ignored: input/catastro, input/lidar,", "  output/, private/   ·   nothing pushed yet"])
    box(ax, 4, "person", "Docs", ["docs/NOMAD_ANALYSIS.md, NOMAD_FUNCTIONS.md", "docs/LEGAL_NOTES.md (photo sources)",
                                             "docs/AI_LOG.md (repo root)", "  0_START_HERE.md"])

    # ---- arrows ------------------------------------------------------------------------------------------------------
    right = lambda b: (b[2], b[1])
    left = lambda b: (b[0], b[1])
    for s, i in ((s_insp, i_build), (s_photo, i_photo), (s_addr, i_addr), (s_lidar, i_lidar), (s_person, i_corr)):
        arrow(ax, right(s), left(i))
    arrow(ax, right(s_app), (COLS[2][0], f2[1] + 0.6), rad=-0.15)
    arrow(ax, right(s_model), (COLS[2][0], f2[1] - 1.2), rad=-0.2)
    arrow(ax, right(s_model), (COLS[2][0], f3[1]), rad=-0.1)
    arrow(ax, right(i_photo), left(f1))
    arrow(ax, right(i_build), (COLS[2][0], f2[1] + 1.2), rad=0.1)
    arrow(ax, right(i_addr), (COLS[2][0], f2[1] + 0.9))
    arrow(ax, right(i_lidar), (COLS[2][0], f2[1] - 0.2))
    arrow(ax, right(i_corr), (COLS[2][0], f3[1] - 0.4), rad=0.1)
    arrow(ax, right(i_corr), (COLS[2][0], f4[1] + 0.8), rad=0.15)
    xc = COLS[2][0] + COLS[2][1] / 2
    for a_, b_ in ((f1, f2), (f2, f3), (f3, f4), (f4, f5)):
        arrow(ax, (xc, a_[4]), (xc, b_[3]), colour="#2E7D4F")
    arrow(ax, right(f1), left(o_priv))
    arrow(ax, right(f2), left(o_fac))
    arrow(ax, right(f3), left(o_inv))
    arrow(ax, right(f4), left(o_open))
    arrow(ax, right(f5), left(o_exp))
    arrow(ax, (COLS[3][0] + 1.0, o_open[4]), (COLS[3][0] + 1.0, o_chk[3]))
    arrow(ax, right(o_exp), (COLS[4][0], w_app[4] + 0.3), rad=0.12)
    arrow(ax, right(o_open), left(w_nb), rad=-0.15)
    arrow(ax, right(o_chk), left(w_nb), rad=-0.2)

    # ---- legend ------------------------------------------------------------------------------------------------------
    names = {"open": "open data / team data (licence allows publishing results)", "private": "private use only (stays on this computer)",
             "person": "checked by a person", "model": "model or library", "code": "NOMAD's own Python code",
             "out": "file NOMAD writes", "no": "not used"}
    for i, (k, (fc, ec)) in enumerate(KIND.items()):
        x = 0.2 + (i % 4) * 6.7
        y = min(cursor.values()) - 0.25 - (i // 4) * 0.5        # under the lowest box
        ax.add_patch(FancyBboxPatch((x, y - 0.28), 0.5, 0.28, boxstyle="round,pad=0.01,rounding_size=0.05", fc=fc, ec=ec, lw=1.2))
        ax.text(x + 0.65, y - 0.14, names[k], fontsize=9.5, color=INK, va="center")
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"facade_pipeline.{ext}", facecolor=PAPER, bbox_inches="tight")
    plt.close(fig)
    print(FIG / "facade_pipeline.png", FIG / "facade_pipeline.pdf", sep="\n")


if __name__ == "__main__":
    main()
