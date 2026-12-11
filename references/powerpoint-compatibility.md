# PowerPoint compatibility and engineering notes

## Target

Microsoft PowerPoint 2019/2021/365 for Windows and Mac, and PowerPoint for the web.
Built and verified on PowerPoint for Mac 16.114 (macOS 26). Every deck is plain OOXML
(.pptx) - no macros, no add-ins.

## What is written, and how it degrades

| Feature | OOXML | Older PowerPoint |
|---|---|---|
| Fade/Push transitions with exact duration | `mc:AlternateContent` with `p14:dur`, fallback `p:transition` | plays with standard speed |
| Morph | `p159:morph`, fallback Fade | Fade |
| Object animations | `p:timing`, preset ids identical to PowerPoint UI presets | identical (2007+) |
| Kinetic by-word build | `p:iterate type="wd"` | identical |
| SVG logos/icons | `asvg:svgBlip` + PNG fallback | PNG shown |
| Native charts | `c:chartSpace` via python-pptx, styled | identical |
| Picture cropped to ring | picture with `prstGeom donut` | identical |
| Embedded video | `p:pic` + `a:videoFile` (2006 video rel) + `p14:media` (2007 media rel, same part), `mediacall` playFrom in the main sequence, `p:video/p:cMediaNode`, an interactive `togglePause` sequence | PowerPoint 2010+ plays it; older shows the poster |

## Fonts

Archivo and Inter are referenced by name (theme major/minor fonts and explicit runs).
They must be installed where the deck is presented or PowerPoint substitutes a
fallback. They are free (SIL OFL) and in `assets/fonts`. To make a self-contained file:
PowerPoint > Preferences > Save > "Embed fonts in the file" (Mac) or File > Options >
Save > "Embed fonts" (Windows) before sending. QA reports `fonts.installed` for the
build machine.

Font naming matters on Mac: weights are separate family names - `Archivo Medium`,
`Archivo Light`, `Inter SemiBold`, `Inter Medium`; `Inter` + bold for Inter Bold.

## Text layout model

PowerPoint for Mac pitch = 1.2 x size x line spacing for these faces; the first line is
shorter when spacing > 1. Widths run 2-5% wider than FreeType advances (hinting); the
per-face factors in `textfit.WIDTH_FACTOR` are conservative. Text boxes use zero insets
and `normAutofit` (PowerPoint shrinks only if a user later adds text).

## Automation (Mac)

- PowerPoint is sandboxed. Jobs are staged in
  `~/Library/Containers/com.microsoft.Powerpoint/Data/Documents/cps_render/` so no
  "Grant File Access" dialog blocks automation; results are copied back.
- AppleScript: `save as PDF`, `save as movie` (MP4 1920x1080, clicks auto-advance) and a
  read-back of `slide show transition`, `timeline > main sequence > effects` and text-range
  bounds. A process lock serialises jobs; staged files have unique names; lost connections
  (PowerPoint crash after a heavy movie export, error -609) trigger relaunch and retry.
- The first run may ask the user to allow automation of PowerPoint (System Settings >
  Privacy & Security > Automation). Only the user can grant this.

## Windows

The .pptx is cross-platform. The render/verify layer is Mac-only (AppleScript). On
Windows the same checks could be driven through PowerPoint COM (`Presentation.SaveAs`
with `ppSaveAsPDF` / `CreateVideo`, `Slide.TimeLine.MainSequence`) - not implemented here.

## Known limitations

- Fonts are not embedded automatically (see above).
- Table rows cannot be animated individually (PowerPoint limitation).
- Chart builds: category/series builds are native; per-point custom timing is not.
- The packet motion path is relative to slide size; if a user moves the boxes, the path does not follow.
- Template-slide reuse copies pictures, shapes and groups; charts or embedded OLE objects
  in a reused slide are not supported (the approved asset slides contain none).
- LibreOffice is not used: it does not implement Morph and renders Archivo/Inter
  differently. Without PowerPoint, decks still build and pass structural/design QA.
