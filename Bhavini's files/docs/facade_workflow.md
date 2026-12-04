# NOMAD facade workflow: windows, doors, balconies and floor heights from one photo

Agreed with the user on 10 Nov 2026 on Av. Diagonal 413 (9331705DF2893A). Use this for every facade.
Order matters: **always correct the image first**, then measure, then detect, then apply the architectural rules.

## 0. FIRST STEP, ALWAYS: the City in 3D model (user, 3 Dec 2026: "this is the basis of any facade development")

Before any photo is read:
1. Take the building from the City in 3D model (Catastro INSPIRE parts, ground 4,5 m + 3 m per upper floor):
   its street front width and the height of EVERY part standing on the street line.
2. The facade's size and outline = the model's front elevation (its silhouette seen from the street, stepped where the
   parts have different heights). This size is ALWAYS right. Never draw at a photo height, never ask which height to use.
3. Make the picture `drafts/<ref>/model3d_city.png` (`facade_library.model3d`, run by `draw`): 3D from the street,
   at an angle and from behind, plan of the parts with the street front, and the model's front elevation with its dimensions.
   It is the first view ("City in 3D") of every building in the booklet.
4. Corner buildings: the model shows the corner (chamfer / slanted face). Every face of the building on the street is part
   of the facade; read each face on the photos and draw it.
5. Only then: overlay the straightened photos on these dimensions (they are reference) and read the facade details on top
   (openings, balconies, doors); LiDAR helps with the details, not with the size.
6. Openings exist only where the model has that floor at that place (`up_at`); photo floors above the model are not drawn.

## Inputs

| What | Source | Licence / note |
|---|---|---|
| Facade photo, 1 per property | Catastro `OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral=<ref14>` | Stays on this computer. Only what we make from it (counts, sizes, drawings) is shown, with "Source: Dirección General del Catastro, accessed <date>". Never on the site, GitHub or to the team. |
| Street front length, floors above ground | Catastro INSPIRE buildings (`0_shared_input/catastro/buildings.json.gz`) | |
| Street level and facade height | ICGC LiDAR v3.1 grids (`0_shared_input/lidar/grid`) | CC BY 4.0 |
| Detector | Grounding DINO base (Apache-2.0), in `tools/train-venv` | |
| Backup photo | Mapillary (CC BY-SA, account needed) | Only when the Catastro photo is bad. |

Not used: OpenStreetMap (181 buildings in the city have any facade tag), airborne LiDAR for openings (sees roofs, not walls).
Google Street View: used since 2 Dec 2026 on the user's decision (terms flagged once). Private like Catastro: see "System v2" below.

---

# SYSTEM v2 (3 Dec 2026): street by street, one winter photo, drawn on the model box

Agreed on Av. Diagonal 381-383 (9933102DF2893D, approved 3 Dec 2026). This is now THE method; v1 below stays as history
and for its rules (symmetry test, repetition, detection rules). Every building is a DRAFT until the user approves it
(approve / reject / correct), one by one.

## A. Taking the pictures
1. **Find the panoramas without a browser.** Google's `maps/photometa/v1` (pb with `!2s<panoid>`) for one seed panorama returns
   every panorama around it with exact lat/lon, camera heading, and the date of each historical capture
   (`d[1][0][5][0][3][0]` = panoramas, `[8]` = index -> [year, month]; no entry = current capture). One seed per street
   (from the Maps pano link once) is enough: walk from panorama to panorama along the street.
   `GeoPhotoService.SingleImageSearch` is decommissioned (do not use).
2. **Choose the date: winter first.** Barcelona's plane trees hide the lower floors from May to November. Order:
   Jan-Mar captures (bare trees) > Oct-Dec > summer. Newer beats older only between two winter dates.
3. **Choose the spot: across the street, near square-on.** The panorama on the far side of the road (or the central lane),
   whose foot on the facade line is closest to the building's middle; the whole building plus 6 m of each neighbour must fit
   within about 60 degrees either side. Diagonal is wide (50 m): from the far side one photo holds the whole facade.
4. **Straighten exactly, not by guessing lines.** We know the wall (Catastro footprint side on the street, UTM 25831) and the
   camera (panorama position, 2,5 m high). Every facade point (metres along, metres up) is projected into the panorama and
   read from 30-degree tiles (`streetviewpixels` thumbnail, 1024x640). Result: an orthophoto of the wall, 3 cm a pixel,
   6 m into each neighbour. Vanishing-point straightening (v1 step 1) fails on near-frontal photos: not used for Google.
5. **Privacy.** Everything Google (tiles, orthos, boxes, drafts read from them) lives in
   `private/google_streetview_PRIVATE/<ref>/`, `_PRIVATE` names, never uploaded, never an artifact, never GitHub.
   The library page is local only (localhost).

## B. Which picture is better: the two workflows compared (Diagonal 381, 3 Dec 2026)
| | Summer merge (8 views + SAM 3 masks + fill) | One winter photo (Jan 2022) projected |
|---|---|---|
| Trees | hide floors 0-3 in every view; fill predicts | bare branches: every floor readable |
| Left/right | **mirrored** (facade A->B drawn left to right) | correct (left end set by the viewer's right hand) |
| Rhythm of bays | right within 0,2-0,6 m once flipped | right |
| Narrow edge bay (gate + small window per floor) | missed | seen (after the user's mark) |
| Galleries | 1 m off (1,0-5,0 instead of 2,0-6,0) | right |
| Upper floors 6-7 | invented middle balconies | read as they are |
| Time | 8 views, masks, merge, fill: long | one photo: short |
Decision: **one winter photo, projected, is the source; the original photo is always right.** The merge is kept only when no
winter date exists, and then SAM 3 is used only for obstruction masks, never to decide openings.

## C. Selecting the building and boxing its boundary
1. Street front = the Catastro footprint side(s) facing the street (sides in one line are joined: 381 = 27,48 + 2,19 m).
   Check house numbers in entrances.json (one building can carry two numbers: 381-383).
2. Render the ortho 6 m into each neighbour and box the footprint ends.
3. Confirm each end by eye with a visible break: **wall colour and texture** (render, stone, brick, window surrounds,
   ornament), party wall, cornice height, a balcony line that stops. Neighbours can share the same structure and floor
   lines and still be different buildings (user, 2 Dec).
4. **Narrow bays at the edges**: look for a thin column of small windows or a gate at each end before closing the box;
   on 381 one was missed and the user marked it.
5. Left / right = as a person in the street facing the facade sees it. On Diagonal's south (odd) side east is left.
   Every picture says "left = <neighbour>" and is checked against the original photo.

## D. Reading the facade (by eye, against the original)
Side by side: the original photo (straightened) and the reading. Per floor from the ground up:
ground floor (shopfronts, doors, gate, garage); each upper floor (balcony + door, window, gallery, small window);
the column grid (x of each bay axis). Where trees, signs or awnings hide a part, it is **inferred** (dashed) and says why.

## E. Symmetry and repetition (rules from v1, kept)
- Symmetry is a **test**: >= 60 % of seen openings have a mirror partner within 0,8 m. Pass -> hidden parts from the mirror.
  Fail -> no mirror.
- Repetition: typical floors share one template per column; a hidden cell takes its column's typical opening (inferred).
- Ground floor, first floor and attic keep their own patterns.
- Edge bays and one-off columns are never "corrected" into the rhythm.

## F. Drawing on the model box
The City in 3D model is the frame: width = the street front, height = 4,5 m ground + 3 m per upper floor (user: "keep the
model's"). Openings are placed by their position in the bay grid, scaled from the photo across, and set to standard heights
up: shopfront 0-3,0, door 0-3,4 (main door +0,3); upper floors: balcony slab to +1,0, balcony door slab to +2,4 (+2,6 on
floor 1), window +0,9 to +2,4, gallery +0,1 to +2,9. Inferred = dashed.

## G. Street elevation
`street_elevation.py <block>` lays every building of a block front side by side from the Catastro footprints and the model
heights, left to right as seen from the street; each building shows its draft (or approved) facade where one exists.

## H. Status and approval
draft (made by NOMAD) -> the user: approve / reject / correct. Only `facade.py <ref> approve` copies a facade to
`approved/` and into `app/data/facades.json`. Drafts live in `3_facade/library/drafts/<ref>/` and the private library page
`private/facade_library_PRIVATE/index.html` (approve / reject / correct + notes per building, "export my decisions").

## I. What the first night of the library taught (3 Dec 2026)
- **Read each building on its own strip first** (`facade_strip.py <ref>`: every straightened view side by side with the
  Catastro ends in pink). The best view is often not the newest: an old winter view can be the only one without a holm oak.
- **Repaints show up in the history**: several fronts changed colour (cream -> white, brown -> white, brick repainted pink).
  Openings stayed the same, so an older clear view is still a valid source; the note says so.
- **The pink Catastro ends can sit metres off** on one view (the church 9934605 was 3 m shifted). Always box the building by
  material and neighbours, never by the pink lines; record read width vs Catastro width and every conflict.
- **Two views can disagree on heights** (9934610: ~15 % taller on one view: camera height / distance error). Keep the levels
  of the view square-on and closest, and say which.
- **Floors seen vs model floors**: when the photo shows more floors than the model box, those floors are not drawn and the
  draft says "photo floors [..] above the model box" (3 buildings so far). When fewer (churches, low wings), the box is too
  tall: noted, not changed (the model box is the user's rule).
- **Corners**: rounded corner towers are drawn flat on the street line, with a note.
- **Non-housing** (churches, offices, bank) are read the same way; the note says the use.
- **One GPU job at a time**: two SAM 3 queues on the 6 GB card (with Enscape open) made each building ~5x slower.

## Steps (scripts in `3_facade/code/`)

1. **Straighten the photo** (`facade.py (step 1) <ref>`)
   - Lens bend: choose the correction that makes the vertical lines meet in one point.
   - Vertical and horizontal vanishing points give the camera turn and focal length; turn the photo to face the facade.
   - Out: `3_facade/output/<ref>/straight.jpg`.
2. **Heights from LiDAR, measured at the facade** (`heights.py`)
   - Street level = LiDAR ground on the pavement strip 1-4 m in front of the facade line (not a wide window around the plot).
   - Facade height = median LiDAR top in the strip 0,5-2,5 m behind the facade line = top of the front wall (cornice). Rooftop huts, tanks, pediments and lower back parts are not the facade height.
3. **Edges and scale** (`facade.py (step 3) <ref>`)
   - Up: the LiDAR facade height sets metres per pixel.
   - Across: of the long vertical lines either side of the centre, take the pair that makes the width equal the Catastro street front at that same scale (outer side of corner pilasters).
   - Check: across and up scales must agree within 3 %. If not: "check on site".
   - Which footprint side is the street front: the one whose length fits the photo.
4. **Detect openings** (`facade.py (step 3)`)
   - Grounding DINO on the facade between the strongest edge lines (keep this crop fixed: the same picture gives the same boxes), whole and in enlarged tiles; then the ground floor alone; then **bay by bay** (each floor x column cell, enlarged) for balconies ("balcony, stone balustrade, curved balcony, balcony railing") and windows.
   - Trees: ask for "tree, palm tree, leaves"; that area is **hidden**, not "no window".
   - Position rules: a balcony stands in the lowest third of its floor; belongs to the floor line nearest its bottom; no balcony search on the top floor (attic); a box that also holds the stone arch under a balcony is still a balcony (only its bottom is used).
5. **Floor lines**
   - Measured from the facade's horizontal lines, set on the balcony bottoms (+0,15 m slab).
   - A floor line must sit above the heads of the floor below + 0,30 m lintel, and not above its own sills.
   - **RULE: the ground floor has its own height; every floor above has one same height.** Fit `line k = g + (k-1)·s` (least squares). What is left up to the LiDAR facade height is the cornice / parapet band.
   - Report the fit and the measured-minus-fit per floor; a residual over 0,5 m is flagged.
6. **Architectural rules on the drawing** (`facade.py (step 4)`)
   - **Template:** on the typical floors every opening has one width and one height (medians of the openings really seen, not inferred); columns line up floor to floor. A box over two doors is split into one per column.
   - **Ground floor:** openings in one rhythm (shopfronts and the entrance under the same arches) share one width and one head; a wide exception (garage door) keeps its own size.
   - **Symmetry is a test, not a rule:** find the mirror axis; the facade counts as symmetrical only if at least 60 % of the openings seen have a partner within 0,8 m of their mirrored place. Then pair openings by order from the outside in (robust to bay windows that stand out), centre the middle one, and rebuild hidden ones from their mirror. If the test fails: column grid only.
   - **Repetition (stamp):** on a typical floor where at least 60 % of openings have a balcony, an opening without one gets the floor's template balcony.
   - **Balconies:** sized from the doors they serve plus the side margin of the middle balcony (least perspective), because parts that stand out of the wall stay in perspective after straightening.
   - Ground floor, first floor (bay windows) and top floor (attic) keep their own pattern.
   - Everything rebuilt from rules or mirrors is **marked inferred** (light grey-blue / hatched).
7. **Draw in the one Rhino file** (`rhino_grasshopper/code/record_facade.py`, run with `run_in_rhino.ps1` while Rhino is closed)
   - `rhino_grasshopper/NOMAD.3dm`, layer `06 NOMAD experiments::facade <address>`: 1 photo straightened (private), 2 facade drawing with floor heights and mirror axis. Backup first; redraw in place. 3D only when the user asks (`ONLY_2D`).
   - Pictures: `rhino_grasshopper/code/capture_facade.py`.

## Outputs per building (`3_facade/output/<ref>/`)

`facade.json` (detections in metres, floor lines measured and fitted, LiDAR front heights, checks), `openings.json` (the drawing: floor, kind, x0, x1, sill, head, inferred), `elevation.png`. Photos and `*_PRIVATE.jpg` stay local.

## Numbers that are ours (assumptions, not law)

Slab 0,30 m; lintel 0,30 m; balcony slab 0,15 m; tolerances 3 % (scales), 0,8 m (mirror), 60 % (symmetry, repetition), 0,5 m (fit residual).

## Law used with the heights

- Decret 141/2012 (converted premises): clear height >= 2,40 m (already in NOMAD's checks).
- MPGM 1999 art. 225: mezzanine (entresolat) clear height >= 2,50 m below and above.
- The PGM's floor heights for planta baixa / plantes pis are **not in our rulebook**; do not use a number until the article is found.

## Known limits

Corner (chamfered) buildings have two facades in one photo: not solved. About 2 minutes per building on the RTX 3060. Read facades on demand (when a building is clicked), not citywide.

## Approval checkpoint (user, 12 Nov 2026)
A facade drawing reaches the app, its 3D and the plans ONLY after the user has looked at its elevation and approved it:
`.venv/Scripts/python 3_facade/code/facade.py <ref> approve`. Approval freezes a copy (3_facade/output/approved/<ref>/);
the app reads only those copies (app/data/facades.json), so later code changes never alter an approved facade until
it is approved again. Approved: Av. Diagonal 413 (10 Nov version). Waiting: Pl. Sortidor 4.
In the app an approved facade gives: the facade drawing in The building, the floors at their measured heights, and the
street face's windows, doors, shopfronts and balconies on the building's 3D. Next: the shop's real openings in the plans.

## Analyse before drawing (user, 12 Nov 2026) — step 3b, `facade.py <ref> analyse`
1. Level: measure the leftover tilt of the horizontals against height on the straightened facade and take it out.
2. Repeat: cut each upper floor into a band (one typical floor high, on its floor line), slide each band up to 0,8 m to
   line it up with a middle floor, and compare the bands (grey-image correlation >= 0,55 = same floor type).
3. Typical floor: blend the bands of a type (pixel median), so trees, blinds and one-off errors fade.
4. Vote: read every floor of a type and keep what most floors agree on, at the median size; then read it as an
   architect: a "window" that is a balcony railing goes; a wide window with a bright pier is two windows; every balcony
   has a door behind it (read above the balcony, or copied from the matching balcony, else centred and inferred).
5. Inventory (inventory.json + analysis_PRIVATE.jpg) for the user to check; THEN draw every floor from its type
   (a lower floor keeps the openings, scaled to fit). Ground floor: shopfronts and doors (a glazed opening under 1,3 m
   wide is a door).
Pl. Sortidor 4: floors 1-5 = one type (balcony + door | pair of narrow windows | balcony + door); ground = shop window,
entrance door, restaurant door. Known limit: real floors here get lower upwards (3,25 / 3,45 / 3,15 / 3,04 m between
balcony bottoms); the drawing keeps the rule "ground floor + equal upper floors".

## Floor heights: ground + one upper height, in 5 cm steps (user, 12 Nov 2026)
Upper floors share one height; only the ground floor differs. Measured on the photo (analysed facades: each floor found
by sliding the typical floor up the levelled facade; others: the reader's balcony-bottom lines), then the best ground
height g and upper height s on a 5 cm grid, with the top floor ending no more than 0,5 m above the LiDAR facade top
(facade.py uniform / floors_uniform, used by every drawing). The 3D city model is NOT a measurement: it sets 5 m + 3 m a
floor from the land registry's floor count, so it is a check only.
- Pl. Sortidor 4: ground 4,30 m, upper 3,15 m; top floor ends at 20,05 m. LiDAR facade top 19,78 m (roof 20,1-20,3),
  city model 20,0 m: all agree within 0,3 m.
- Av. Diagonal 413: ground 5,75 m, upper 3,80 m; top floor ends at 28,55 m, cornice band to the LiDAR top 30,47 m about
  1,9 m (the big cornice). City model 23,0 m is 7,5 m too low: its 3 m a floor does not fit this building's 3,80 m floors.

## Detection rules (user, 26 Nov 2026) — step 3a, inside `read`, `facade.py detection_rules`
Fix the detector's own mistakes right after reading, before analyse/draw. Each fixed opening carries `rules` in facade.json;
the untouched read is kept as `items_raw`. Check: `3_facade/code/rules_check.py <ref>` (City in 3D frame, vs approved).
- R1 balcony door: an opening starting behind a balcony railing (same floor, >= 50 % overlap across) is a balcony door; sill = floor line + 0,05 m.
- R2 a balcony box > 1,8 m tall and <= 3,2 m wide on an upper floor = balcony door with its railing (wider = a real balcony along several bays).
- R3 no opening crosses a floor line: head <= next floor line - 0,30 m (lintel + slab, ours); sill >= own floor line.
- R4 repeat: same kind on one floor share sill and head (median); balcony doors on the middle upper floors share them measured from their floor line.
- R5 duplicates (same kind, same floor, > 50 % overlap across AND up) merged, the wider kept; openings < 30 % of the median size of their kind dropped.
Result (E51): Diagonal 413 edge error 46,9 -> 37,0 cm, right kind 20 -> 33 of 51, inside one model floor 33 -> 38;
Sortidor 4 edges 31,5 -> 32,0 cm (no gain), inside one floor 24 -> 28, right kind 13 -> 15.
- 26 Nov (E52): SAM 2 outlines (`facade.py <ref> read sam`) and the detection rules (`read rules`) are OPT-IN, off by default:
  on the final drawing of Diagonal 413 they moved it away from the approved one (11,3 cm plain; 15,5 SAM; 16,1 rules; 19,8 both).
- 26 Nov (E54) STREET FRONT + FLOORS: `facade.building` takes the street front from the Catastro entrance of the photo's address
  (the entrance with the address number, else the first listed), and the floors from the INSPIRE part running longest along
  that side (`front_floors`), not the plot's tallest part. Photo proportions pick the side only when there is no entrance point.

## Learnings from the booklet, 3 Dec 2026 (Diagonal 401 + 405-407)
- Old buildings with tall floors: the photo shows FEWER floors than the City in 3D model. Keep the model size; fit the photo's
  floors into the part the photo top belongs to (`top_m` = photo top, `top_model_m` = that part's model height, e.g. the side
  parts of a stepped front); floors above continue on the model's 3 m. Never draw photo metres raw on the model's 3 m floors.
- The draft is always drawn on the model's stepped silhouette (towers, set-backs), never a plain rectangle.
- Boundary: check the box on EVERY view used, not just the main one (405-407 was right on one view, wrong on another).
- Window widths: read each column's real width against the photo scale; never fall back to a default 1,3 m.
- Floor 1 on grand buildings often has wide GALLERIES (glazed bays), not windows: read them as `g`.
- Continuous balconies that run edge to edge (often floors 1-2 and the top floor) are one long walkable balcony; once seen on
  one bay, repeat them across all bays, and round the corner on corner buildings.

### Learnings, 3 Dec 2026 (corners, morph, balconies)
- **Corners: check both ends of the main front.** A street edge of the Catastro footprint with no neighbour within 1 m and a Street View capture 4-25 m in front of it is a street face. Faces run left side street, left corner, main front, right corner, right side street; each is drawn on its own wall plane.
- **Morph every face onto the model.** SAM 3 ("building") gives the photo top; the party walls are the nearest strong change of wall colour + texture within 2,5 m of the model ends; the photo between them, ground to top, is stretched onto face width x model height. Renders reach the roof (top + 12 m) so the whole building is always visible.
- **A balcony means a door.** Any window on an upper floor with a balcony in front of it is a full-length balcony door (in code for every draft).
- **Read the whole building on one view.** When the straightened views cut the building, re-read on the view that holds it all (often the nearest, square-on one); its own frame edges are stretched onto the model front.
- **Symmetry and alignment first.** Columns mirror on the axis and repeat floor to floor; a hidden column takes its mirror's openings.
- **Count the floors on the photo, then fill the model with them** (379). When the photo floor count differs from the model, the photo top is scaled onto the model top, so each photo floor takes its real share of the height; no empty model floors on top. Openings are kept or dropped by height, not by floor number.
- **One building, one set of sizes** (9933101). All faces of a building share one window size, one door size, one balcony size and one shop-front size and height; only the floor levels are scaled to the model, the openings keep their size in metres. Repeated floors are drawn identical; each face is mirrored on its own middle.

- 3 Dec (9633917, 9531602): THE WHOLE BUILDING. A building is every part that shares one design language and one Catastro footprint, even with ups, downs and different depths (9633917 = beige wing + glazed strip + grey frame). Never crop to the most striking part; check that the read width is close to the Catastro width (21,75 vs 24,78 m was the warning). When the user draws a boundary, read every opening inside it (9531602: three window columns, not two) and mirror all of them.
- 3 Dec (9633919): EVEN BAYS. Repeating bays are split evenly over the model width (pitch = width / bays); nothing may stick out of the model outline, the top loggia is narrowed to stay inside its tower.
- 3 Dec (9531602): NOTHING ABOVE THE ROOF. On a stepped model, photo-scaled floors can push the top row over a lower roof. Draw such fronts on the model's own floors (levels_m/top_m kept as *_photo), and facade_corner.py drops any opening whose top is above the model roof at its own x.
- 3 Dec (9934610): EVERY READING ACROSS SEVERAL VIEWS. Put the best views side by side on one metre grid before reading (floor by floor, column by column); a column seen on only one floor of one view (the middle arched door on V5) is a whole column on all floors. Never read from one view only.

## Rules added 3 Dec 2026 (evening, booklet notes)
- BUILDINGS WITHOUT STOREYS (church 9934605): never squeeze them into the 4,5 + 3 m grid. The reading gives `true_height_m` and the openings in photo metres (`abs`: [kind, x0, x1, z0, z1, seen]). The face is drawn 1:1 (morph stretch x1.0 / x1.0), with no storey lines, and still mirrored about the model face's middle.
- NOT THIS BUILDING (9632707): when the photos show that a footprint part is the neighbour, list it in the face reading as `not_ours_m` and draw it as no building.
- ONE BUILDING, ONE LANGUAGE ACROSS FACES (9632707, 9933301): every face of a corner building uses the main front's opening kinds, floor levels, shop-front head and height. A ground floor of windows stays windows on every face.
- NOTHING OUTSIDE THE OUTLINE, IN CODE: facade_library.to_model cuts every opening at 0 and W.
- CORNER METHODS PICTURE: the booklet's Methods view for a corner building is the City in 3D faces sheet, never the old single-front comparison.
- PREDICT FROM REPETITION, IN CODE (9934607): facade_library.grid_fill. A column of openings on 3 or more upper floors is filled on every floor where it is blank, drawn dashed (inferred). The roof test removes anything above the model.
- NOTHING ABOVE THE ROOF, ALSO FOR SINGLE FRONTS (9934607): each opening is tested against the model roof at both its ends and its middle.
- EVEN SPACING = EQUAL GAPS (9232616): n windows across a face leave equal gaps at both edges and between the windows.
- READ EACH CORNER FACE ON ITS OWN FLOOR GRID (9933301): when a face's photo already sits on the model floors (morph), read it on the model grid, not on another face's photo levels.

### Rules added 3 Dec 2026 (late notes: 9934605, 9232614, 9432914, 9432911, 9232612)
- **One height, one scale across the faces of a corner.** All faces of one building are drawn on one ground line and one metres-per-inch; the same opening in two faces gets literally the same size.
- **The street line must be a street face.** A parcel whose only Catastro address point is a "Parcel" centroid can pick a party wall as its front. Check the front on the footprint and the Street View car positions; if it's wrong, pin it in `views.json` ("facade": the City in 3D main front). `facade_corner.faces` falls back to the longest street face with captures in front of it.
- **Attic floors keep their own rhythm.** Mansard dormers can sit *between* the balcony columns. `grid_fill` does not copy columns into a floor that has attic windows.
- **True height from LiDAR, stepped.** When the 4,5 + 3 m model is far below the LiDAR wall top (palaces, churches), draw 1:1 at the LiDAR height (`true_height_m`). Use `true_profile_m` [[x0, x1, h]] for parts of one face at different heights (palace + low annex).
- **Photo 1:1 under the drawing.** If a render reads the wall short or tall (wrong distance), `photo_top_m` (the wall top seen on the photo) scales it to the LiDAR height in the morph.
- **SAM 3 for openings.** Run window / door / balcony on the clearest wall-plane photos, check on a second date, mirror on the axis, then drop false hits by eye.

- 4 Dec 2026 (9633916, approved): ONE BUILDING = ONE ROW SYSTEM. Every face of one building shares the same floor levels, ground head, window rows, opening sizes and top row; towers and wings sit on those rows too. Check the rows of all faces against each other before posting (same z0/z1 per floor on every face).

## 4 Dec 2026: CLICK TO GENERATE (City in 3D -> automatic draft)
- Click any building on City in 3D (local site, http://127.0.0.1:8766/app/index.html). Approved facade -> shown solid. Draft -> shown pale. Otherwise the app POSTs /api/facade_generate {ref}; library_server.py queues it (one at a time) and runs 3_facade/code/facade_auto.py <ref>.
- facade_auto steps: City in 3D front (street_elevation) -> building -> Street View panos -> straightened views -> SAM 3 -> select clearest view -> auto_read (rulebook in code) -> draw on the model box -> sheet -> booklet page ("From the 3D map · automatic draft") -> export.
- auto_read rules: boxes whose centre is outside the front or > 25 % on the neighbour dropped (R01); overlapping boxes keep the best score; boxes taller than a floor dropped; ground = boxes starting at the photo's street line; upper rows seen >= 2 times map to model floors 1..n-1 (rows above the model not drawn, R14); columns = centres seen on >= 2 floors; ONE width per column (R07), gaps inside a run filled as hidden (R11); balcony over one column = that column's median width, centred; balcony behind -> balcony door (R10); symmetry test about W/2 mirrors columns + ground (R06).
- Map: app/data/facades.json = approved only (frozen copies 3_facade/output/approved_library/<ref>/); app/data/facades_auto.json = drafts (pale, "automatic draft, not yet approved"). Drafts wait in the booklet like any other; approval moves them to solid.
- Street View is private: generation runs only on this computer. The share copy keeps facades_auto.json empty.
- Booklet Learnings tab -> Workflow: the whole chain as a diagram (13 steps, correction loop, learnings loop).

## 4 Dec 2026: FAST PATH (user: "10-15 seconds max")
- 3_facade/code/facade_fast.py runs as ONE open process in tools/sam3-venv, started by library_server.py at start-up (about 15 s once): SAM 3, the Catastro footprints and an index of every Street View panorama seen so far stay loaded.
- A click: City in 3D front computed in memory (street_elevation.compute, kept as street/by_ref/<ref>.json) -> nearest cached panorama (a short walk only on new ground) + its 12 nearest spots' dates in parallel -> ONE best view (winter first, square-on, whole front; steeper ends only if nothing else) -> every tile downloaded 16 at a time, straightened at 0,04 m -> SAM 3 (window, door, balcony, shop window) -> auto_read with the rulebook -> draft.json -> facades_auto.json.
- Measured: 5-9 s per click (browser click to pale draft on the map 5,4 s). The newest click goes first.
- Then in the background (facade_auto.py finish <ref>): the pictures, the sheet and the booklet page.
- New reading rules: STRIP WINDOWS (windows covering >= 70 % of the width on most floors = one band per floor, same ends); no two column openings overlap (width stops 0,15 m before the next column); a draft more than half inferred, or read from a steep view only, is marked WEAK (needs reading by eye).
- If no view sees the front, the click says so (no slow fallback: it would fight SAM 3 for the 6 GB card).

## 4 Dec 2026 (later): FASTER + NEVER READ A NEIGHBOUR'S WALL
- Straightening in one pass: each pixel takes its nearest photo tile; only the tiles used are downloaded (32 at a time). Same picture, 0,6-0,7 s instead of 1,7-2,5 s.
- SAM 3 mask sizes are measured on the graphics card, all masks at once.
- While idle, the server drafts the clicked building's block neighbours ahead (newest click still goes first).
- SIGHT LINE TEST: a Street View spot is used only if no other Catastro building (1+ floors) stands between the camera and the front (its middle and both ends). Found on 0055640: the camera was 20 m away with three buildings in between, so SAM 3 read the neighbour's wall at the wrong scale. Now that click says "other buildings stand between every Street View spot and this front (it faces a courtyard or a neighbour, not a street)" instead of drawing a wrong draft. 0153604 moved from an empty weak read to a full 3-column read.
- ADDRESS: drawings say "Av. Diagonal N" only for the library's Diagonal blocks when the number fits the block's range and side; otherwise the app's premises census street, else "No. N (block)". Drafts redrawn; approved drawings untouched.
- Measured through the server: cached area 3-4 s, library refs 0,3-2 s, new ground 4-15 s.
