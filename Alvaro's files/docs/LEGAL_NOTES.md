# Facade photos: what NOMAD may use, and how (Alvaro's decisions, 22 Nov 2026)

What the app shows is always NOMAD's own reconstruction (sizes, positions, kinds of openings), never a photo from the
Catastro or any map service. These notes are our reading of the terms, not legal advice.

## Decisions

| Source | Decision | Why |
|---|---|---|
| Catastro facade photos | Used, on this computer only (`private/catastro_facade_photos/`, git-ignored). Only the transformed result goes to the app, citing "Dirección General del Catastro" and the access date. | Catastro download licence (licdescargaES.pdf): clauses 5 and 8, the original may not be published untransformed; clause 6, transformed information may be used publicly; clause 12, cite the DGC and the date. Recorded in `Bhavini's files/docs/licences.md`. |
| Google Street View | **Not used at all** (Alvaro, 22 Nov 2026): not downloaded, not screenshotted, not processed, not looked at to settle a facade. | See the Google terms below. |
| Mapillary street photos | Allowed as a second photo when the Catastro one is not enough. | CC BY-SA 4.0: credit the photographer and Mapillary; share-alike: a facade reconstruction built from a Mapillary photo is published under CC BY-SA 4.0 too. Needs a free API token that Alvaro creates. |
| Our own site photos | Allowed as a second photo. | Ours. They show people and number plates, so under the GDPR they stay private like the Catastro photos; only the reconstruction is shown. |
| A person's check | Allowed, written in `3_facade/input/corrections/<ref>.json` with its source. | A fact a person knows or checks (e.g. "the narrow strip belongs to Diagonal 419") is not a copy of anyone's image. |

## Open point

Before NOMAD becomes a public product, ask the Catastro for written confirmation that publishing measurements derived
from its facade photos is allowed (the download licence is dated 2011 and does not name the photo service). Alvaro: later.

## Google terms read on 22 Nov 2026

- Google Maps Platform Terms of Service (https://cloud.google.com/maps-platform/terms), section 3.2.3:
  - (a) No Scraping: "Customer will not export, extract, or otherwise scrape Google Maps Content for use outside the
    Services", including "(ii) bulk download ... Street View images".
  - (c) No Creating Content From Google Maps Content: "Customer will not create content based on Google Maps Content",
    for example "(v) construct an index of tree locations within a city from Street View imagery" and "(vii) use Google
    Maps Content to improve machine learning and artificial intelligence models, including to train, test, validate or
    fine-tune the models".
- Google Maps Additional Terms of Service (https://www.google.com/help/terms_maps/, last modified 27 Jan 2026),
  section 2: no "copy the content" (2.2), no "mass download or create bulk feeds" (2.3), no "create a new product or
  service based on Google Maps" (2.1).
- Google's geo-guidelines (permissions page) cover showing screenshots and embeds with attribution, not deriving data.

## Checked again on 28 Nov 2026 (Pujades 123: could Google Earth / Street View images, kept private, be stitched?)

No. Read on 28 Nov 2026: Google Maps End User Additional Terms (last modified 27 Jan 2026), Google Earth End User
Additional Terms (https://maps.google.com/help/terms_maps-earth/, last modified 4 Jun 2025), and the geo-guidelines
(https://about.google/brand-resource-center/products-and-services/geo-guidelines/):
- Street View: "You may not screenshot Street View imagery ... for any purpose"; "Merging or stitching together multiple
  Street View images" is not allowed; "Creating data from Street View images, such as digitizing or tracing information
  from the imagery" is not allowed, for academic, nonprofit and commercial projects alike.
- Google Earth: research use is allowed, and exporting "a handful of static images" with attribution, non-commercially;
  but its output may not be used "to reconstruct 3D models or create similar content".
- Private use is no exception in these terms; Google "can't tell you if your use ... would be fair use".
Decision kept: no Google imagery. Use Mapillary (CC BY-SA 4.0) or our own site photos instead.

The NOMAD app's outbound "Open this location in Google Street View" link (it shows no Google image) is unaffected.
