# Pipeline diagrams (docs)

Two pipelines drawn the same way so they can be compared: **NOMAD** (every source, store, script and website file, and
how data flows between them) and **MiraTuZona** (reverse-engineered from its public site, 22 Nov 2026). Each comes as a
diagram page with a key table, as a Miro board (editable shapes), and as a pseudocode poster.

## Structure

```
docs/pipeline_diagrams/
├── README.md
├── code/
│   ├── diagrams.py          # the whole test: nomad, miratuzona, miro, poster, trim
│   ├── nomad.pseudo         # NOMAD's pipeline as pseudocode (the poster's text)
│   └── miratuzona.pseudo    # MiraTuZona's pipeline as pseudocode
└── output/                  # on GitHub: our own drawings, small
    ├── nomad_pipeline.html, miratuzona_pipeline.html    # the diagram pages (diagrams.py)
    ├── nomad_pipeline.png                               # a picture of the NOMAD diagram
    ├── nomad_miro.svg, mtz_miro.svg                     # Miro canvas-composer boards (diagrams.py miro)
    ├── nomad_pseudo.html, mtz_pseudo.html               # pseudocode posters (diagrams.py poster)
    └── *_pipeline_pseudocode.png                        # the posters as pictures (diagrams.py trim)
```

Screenshots taken to make the pictures (`*_raw.png`) and the trim step's check copies (`chk_*`) stay local.

## How to run

From the repo root:

```
python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py"                    # both diagram pages
python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py" miro nomad         # or: miro mtz
python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py" poster "Alvaro's files/docs/pipeline_diagrams/code/nomad.pseudo" "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py" "Alvaro's files/docs/pipeline_diagrams/output/nomad_pipeline.html" NOMAD "<credit line>" "Alvaro's files/docs/pipeline_diagrams/output/nomad_pseudo.html"
python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py" trim               # needs Pillow (.venv-gpu has it)
```

To change a diagram, edit the NODES / EDGES lists inside its function in `diagrams.py` and run it again.

## Results

- The NOMAD diagram covers every source, store, script and website file of the pipeline, with ids (S1, D2, F3...) that
  the posters and the key reuse.
- The MiraTuZona diagram lists its build, report and quiz, with seven caveats (crime and price scales, odd numbers,
  licences, AI on top, user data, unverifiable claims).

## Sources and licences

- NOMAD: this repository. MiraTuZona: its public site miratuzona.com, read on 22 Nov 2026 (our reading; dashed boxes are
  inferred).
- Miro boards follow Miro's canvas-composer SVG format.

## Limits and next steps

- The NOMAD diagram describes the repository as of 30 Nov 2026: update it when the folders change (for example this
  reorganisation of Alvaro's files).
- 14 Dec 2026: the retail rule "keep it a shop" is out of the HTML and Miro files (NOMAD no longer uses it, because it did
  not work well). The two NOMAD pictures (`.png`) are older and still show it.
- Nothing here is published; the pages stay on this computer until the team decides.
