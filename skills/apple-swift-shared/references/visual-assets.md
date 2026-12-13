# Images, icons and renders

Pictures of things the house owns (a car, a generator, a charger) show up on dark cards in every front end. These are
the ways they went wrong.

## Cutouts on dark backgrounds

1. Check whether the image already has a transparent background before cutting anything out.
2. After cutting a subject out of a white or grey background, recolor the light pixels along its edge to the color of
   the subject pixels next to them (sample inward a few pixels). Don't use a plain brightness threshold.
3. Check the result on the app's darkest background, at the size it's actually drawn.

Why: about 5,000 near-white edge pixels per car image made a jagged light outline along a black roof on the dark
screens. A brightness-threshold cutout of another image kept the grey backdrop as a fake "shadow".

## Large images drawn small

Resample a large image once, to the exact pixel size it's shown at (points × the screen's backing scale), with
high-quality interpolation, and cache that copy per size. Don't let the view shrink the original every frame. Why: on a
non-Retina external monitor, the Mac drew a 1600 px car at about a third of its size without smoothing and added stair
steps that weren't in the file. Retina screens hid it.

## Photoreal 3D of a specific product

Before promising a 3D version of a particular product (a car model), set expectations:

- Free low-detail models and AI image-to-3D come out toy-like: melted wheels, lumpy panels, invented logos. Only a
  professional model, with a matching wheel model, gets close to the product renders the 2D images came from.
- Do a cheap test render before hours of restyling, and offer keeping the 2D images.

Why: a restyled free model looked like "a video game car" and was rejected; the AI-generated one was worse.

For building and lighting 3D models in a floor plan (Blender scripts, export formats, orientation), see
`3d-floor-plan.md`.
