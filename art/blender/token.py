"""Chunky 44 cm arcade token in four LODs for the GPU pile renderer and the loose-coin physics.
Mesh is Y-up in Unity (flat faces along +-Y). Relief details (star, bead ring, reeded edge) are
procedural in OBT/Token, so the mesh only carries the silhouette: raised rim, recessed field, rounded edge.
Run: blender -b --factory-startup -P art/blender/token.py"""
import os, sys, math
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

R = 0.22
H = 0.026  # half thickness (5.2 cm token)


def mirror(top):
    """Top-half profile (center -> edge) to a closed lathe profile (bottom center -> top center)."""
    bottom = [(r, -z) for (r, z) in top]
    return bottom + list(reversed(top))


PROFILES = {
    # LOD0: recessed field, soft ramp, broad rim plateau, rounded milled edge
    'Token_LOD0': (40, mirror([
        (0.000, H - 0.0062), (0.700 * R, H - 0.0062), (0.735 * R, H - 0.0050),
        (0.780 * R, H - 0.0006), (0.800 * R, H), (0.925 * R, H), (0.960 * R, H - 0.0014),
        (0.988 * R, H - 0.0050), (1.000 * R, H - 0.0100)])),
    # LOD1: field + rim + edge (mid range)
    'Token_LOD1': (20, mirror([
        (0.000, H - 0.0055), (0.740 * R, H - 0.0055), (0.800 * R, H), (0.950 * R, H),
        (1.000 * R, H - 0.0090)])),
    # LOD2: beveled disc (far range)
    'Token_LOD2': (10, mirror([(0.000, H - 0.003), (0.930 * R, H), (1.000 * R, H - 0.008)])),
    # LOD3: plain octagonal disc (32 tris) for tokens a few pixels wide and for pile shadows
    'Token_LOD3': (8, mirror([(0.000, H - 0.002), (1.000 * R, H - 0.006)])),
}


def make(name):
    segs, prof = PROFILES[name]
    o = C.lathe(name, prof, 'Gold', n=segs, angle=40)
    me = o.data
    me.transform(Matrix.Rotation(math.radians(90), 4, 'X'))  # faces along Blender Y -> Unity Y after export
    me.update()
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (0.5 + v.x / (2 * R), 0.5 + v.z / (2 * R))
    return o


C.reset()
C.write_palette()
C.export([make(n) for n in PROFILES], 'Token.fbx', do_bake=False)
