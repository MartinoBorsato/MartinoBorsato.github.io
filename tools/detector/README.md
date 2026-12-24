# How the 3D detector was made

Not needed to build the site. Kept so that the model can be redone if the geometry changes.
Paths in the scripts point to the folder where they were first run: change them before use.

1. `LHCb.glb` and `LHCbEventData.json` come from the Phoenix event display (Apache License 2.0).
2. `dec.mjs` (Node, gltf-transform) unpacks the geometry into plain triangles per detector part.
3. `scene.py`, `model.py` cut it open along the beam and close the cut faces.
4. `bake.py` (Blender as a Python module) computes light and shadow and stores them in the model.
5. `tracks.py`, `export.py` add the tracks of the four simulated events and write `static/lhcb.bin`.
6. `illus.py`, `illus2.py` and `penguin.py` render the illustrations of the research topics, and
   `penguin_diagram.py` draws the loop diagram on the penguin. These are drawings, not real events.
