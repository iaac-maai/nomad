# Facade rulebook (private)

Built from 3_facade/library/learnings.json, 2026-12-04. Each rule comes from the user's notes on the approved facades listed under it.

## R01 The City in 3D size is always right (Size and height)

- Rule: Width = the model face (Catastro front), height = the model (ground 4,5 m + 3 m a floor). Photo floors and openings are scaled into that box, never the other way round.
- Exception: Only when LiDAR shows the model far too low (a church nave, a palace counted as few storeys) the face is drawn 1:1 at the LiDAR / photo height, stepped where parts differ (true_height_m, true_profile_m).
- Check: Before posting: drawn height = model height, or a LiDAR value written in the caption.
- Where: facade_library.to_model (fit to the model top); facade_corner.draw_corner true_height_m / true_profile_m; facade_morph photo_top_m
- Learned on: Av. Diagonal 415, Av. Diagonal 417, Av. Diagonal 419-421, Av. Diagonal 371, 9934605DF2893D, 9232612DF2893C

## R02 Step 0: look at the City in 3D model first (Size and height)

- Rule: Every facade starts from the 3D model of the building: its parts, its stepped silhouette and which faces touch a street. The drawing follows that silhouette; nothing is drawn above the roof at its own place.
- Check: The model 3D picture is the first panel of every sheet; no opening above the roof line at its x.
- Where: facade_library.model3d, up_at, outline; facade_corner topx cut
- Learned on: 9933101DF2893D, Av. Diagonal 379, Av. Diagonal 407, Av. Diagonal 426

## R03 The whole building, and only the building (Boundary)

- Rule: Find the entire building on the photo: every wing, bay, glazed strip and step in depth that shares its design language. Box it (photo_edges_m) and stretch that box onto the model face. Nothing may sit outside the outline or above the roof.
- Check: The neon box on the photo covers the whole building and stops at the neighbours; every opening lies inside the drawn outline.
- Where: facade_library.to_model cuts openings at the building ends; facade_corner photo_edges_m; facade_morph user edges
- Learned on: 9633917DF2893D, Av. Diagonal 428, Av. Diagonal 407, Av. Diagonal 426, Av. Diagonal 389, Av. Diagonal 458, Av. Diagonal 430, Av. Diagonal 450

## R04 One building = one design language on every face (One building)

- Rule: All faces and wings of one building share one set of floor levels, one ground head, the same window rows, the same opening sizes per kind and the same top row. Towers and wings sit on those rows too. Only the widths differ between faces.
- Check: Compare z0/z1 of every row across all faces; they must be equal. Same kind = same width and height.
- Where: corner readings share levels_m / top_m / opening_h; docs/facade_workflow.md 'one building = one row system'
- Learned on: 9531607DF2893B, 9632707DF2893B, 9934605DF2893D, 9232612DF2893C, Av. Diagonal 450, 9933101DF2893D

## R05 One height for everything on the same floor (One building)

- Rule: Ground doors, shop fronts and garages share ONE head height (read on the photo, else 3,4 m); no taller main door. Openings in one row of one floor have the same height unless the photo clearly shows otherwise.
- Check: All ground openings end at the same z1.
- Where: facade_library.GROUND_HEAD, ground_head_m
- Learned on: Av. Diagonal 411, Av. Diagonal 417, Av. Diagonal 375, Av. Diagonal 419-421, Av. Diagonal 512

## R06 Symmetry and mirroring (Order)

- Rule: Find the facade axis. Columns, doors, balconies and shop fronts mirror about it; the outer openings sit at equal distances from both building edges. If something is drawn on one side, its mirror is drawn on the other. Symmetry is also a test: if the columns are symmetric but the boundary is not, the boundary is wrong.
- Check: Mirror every row about the axis and compare; edge gaps equal left and right.
- Where: 3_facade/code/align_pass.py (mirror ground, centre long balconies); boundary checked against the column axis
- Learned on: Av. Diagonal 417, Av. Diagonal 430, Av. Diagonal 401, 9933101DF2893D, Av. Diagonal 424, 9934605DF2893D, Av. Diagonal 426

## R07 Alignment: straight columns, one width per column (Order)

- Rule: Openings stack in vertical columns from floor 1 to the top. Each kind has one width in a column; balcony ends line up floor to floor; doors sit under their column. Only break a column where the photo clearly does.
- Check: Every opening centre within 0,05 m of its column; balcony ends equal on every floor.
- Where: align_pass.py snaps to columns (<= 0,35 m) and gives side balconies one width
- Learned on: Av. Diagonal 417, Av. Diagonal 460, Av. Diagonal 444, Av. Diagonal 389, Av. Diagonal 458, Av. Diagonal 424

## R08 Even spacing (Order)

- Rule: Columns are spread evenly over the building (or the bay they belong to), with equal gaps at both edges, as on the photo. Never bunch them to one side.
- Check: Gaps between columns equal; edge gaps equal.
- Where: readings: even column lists; corner faces spaced on their own width
- Learned on: Av. Diagonal 514, Av. Diagonal 458, Av. Diagonal 444, Av. Diagonal 450

## R09 Predict from repetition (Reading)

- Rule: A column of openings that repeats on three or more floors also exists on a floor where it is hidden or blank; draw it dashed (inferred). Floor 1 and the top floor usually repeat the floors in between unless the photo shows a different type.
- Check: No blank cell in a repeated column without a reason seen on the photo.
- Where: facade_library.grid_fill (skips attic floors)
- Learned on: Av. Diagonal 426, Av. Diagonal 438, 9933302DF2893D, Av. Diagonal 424, Av. Diagonal 434, 9232614DF2893C, Av. Diagonal 432

## R10 Balcony means a full-length door (Reading)

- Rule: An opening behind a balcony is a full-length balcony door (people must reach the balcony). An opening with no balcony is a window, not full length, unless the photo shows a French window.
- Check: Every balcony has a balcony door behind it; no full-length window without a balcony or rail.
- Where: rule in facade_library for all drafts
- Learned on: Av. Diagonal 460, Av. Diagonal 379, Av. Diagonal 464, Av. Diagonal 512

## R11 Several views, the clearest one wins (Reading)

- Rule: Read every building on two or three Street View dates. Start from the least-hidden view (SAM 3 hidden %), use the others where they are sharper, and when they disagree the clearer view wins. Only what is hidden on all views is predicted.
- Check: views_used lists more than one view; the source is the least-hidden one.
- Where: facade_library select (SAM 3 hidden share); readings views_used
- Learned on: Av. Diagonal 373, Av. Diagonal 417, Av. Diagonal 432, Av. Diagonal 428, 9232612DF2893C

## R12 Material change = building change (Boundary)

- Rule: A clear change of material, colour or style marks another building, even inside one Catastro parcel (glass penthouse behind, neighbour's tower). Two parcels with one design are one building (merge).
- Check: Each drawn part shares the building's material; parts that do not are not_ours_m or removed.
- Where: facade_corner not_ours_m; buildings.json merged_with
- Learned on: Av. Diagonal 371, 9632707DF2893B, Av. Diagonal 419-421, 9331701DF2893A

## R13 Do not invent doors (Reading)

- Rule: A door is drawn only where the photo shows one. Wall beside a shop front stays wall; a portal is a door, not a garage, when people walk in.
- Check: Every door has a photo box under it.
- Where: reading by eye + SAM 3 door class
- Learned on: Av. Diagonal 409, Av. Diagonal 415, 9331701DF2893A, Av. Diagonal 371, Av. Diagonal 379, 9934605DF2893D

## R14 Photo floors fill the model height (Size and height)

- Rule: Count the floors on the photo. They fill the model height, each as tall as it really is (scaled), so there are no empty or missing floors on top.
- Check: Number of drawn rows = number of photo floors; the top row ends under the model top.
- Where: facade_library levels_m + top_m scaled to the model
- Learned on: Av. Diagonal 379, Av. Diagonal 401, 9632703DF2893B

## R15 Corner buildings: every street face (Corners)

- Rule: A corner building is drawn on all its street faces (side street, corner, main front), each on its own wall plane, photo morphed onto the model face. The street side is found from where the Street View cars stand, never a party wall. A party wall has no elevation.
- Check: Face count = street faces of the City in 3D footprint; each face has its own large view.
- Where: facade_corner.py faces/render/draw; views.json pin; facade_morph
- Learned on: 9933101DF2893D, Av. Diagonal 407, 9432914DF2893C, Av. Diagonal 488, Av. Diagonal 438, 9531607DF2893B

## R16 Curved fronts (Corners)

- Rule: Where the front curves, the openings near the curve reach the edge of the elevation; balconies end at the nearest edge of their own part of the building, never past it.
- Check: Balcony ends coincide with a building edge or a column.
- Where: reading rule
- Learned on: Av. Diagonal 464

## R17 No distortion (Size and height)

- Rule: Never stretch a photo or a reading more one way than the other without a reason. A building with no storeys (church) is read in metres and drawn 1:1. All faces of a corner share one scale and one ground line.
- Check: Stretch x and z close; caption states the scale.
- Where: facade_library abs openings; facade_corner common scale; facade_morph photo_top_m
- Learned on: 9934605DF2893D, 9232612DF2893C

## R18 Use LiDAR and SAM 3 (Reading)

- Rule: Heights are checked against LiDAR at the face; openings (window, door, balcony) are found with SAM 3 on the wall-plane photos and checked by eye. Facade ornament is not an opening.
- Check: LiDAR top and SAM 3 boxes recorded for the face.
- Where: LiDAR front_heights; scratchpad sam3_boxes / sam3_img; facade_morph SAM 3 top
- Learned on: 9232612DF2893C, Av. Diagonal 450

## R19 Find my own errors before posting (Process)

- Rule: Before a correction goes back, run the whole checklist (R01-R22) on every face, not only the point that was asked. When the note says 'find it yourself', compare against these rules and list what was wrong and why.
- Check: The corrected note names the errors found and the rule each broke.
- Where: process
- Learned on: Av. Diagonal 401, Av. Diagonal 389, Av. Diagonal 426, 9232614DF2893C, Av. Diagonal 450, Av. Diagonal 430

## R20 Approved drawings are locked (Process)

- Rule: Once a facade is approved it is never edited by a rule pass or a code change; new rules apply only to drafts not yet approved.
- Check: Rule passes skip the Approved tab.
- Where: align_pass.py and redraw loops skip approved refs
- Learned on: Av. Diagonal 417

## R21 Show each face large (Process)

- Rule: Each face of a corner building has its own large view (about 0,4 inch per metre) so it can be judged, beside the combined sheet.
- Check: Face tabs exist for every face.
- Where: facade_corner face_F<k>_PRIVATE.png; booklet face tabs
- Learned on: Av. Diagonal 444

## R22 Attic floors keep their own rhythm (Reading)

- Rule: Mansard dormers and attic windows sit where the photo shows them (often between the columns); the column fill does not force them onto the balcony columns.
- Check: Dormers match the photo, not the columns below.
- Where: facade_library.grid_fill skips attic floors
- Learned on: 9432914DF2893C
