"""The electronics parts merchants (T03): the 17 parts stalls of `core.layout` (sub-kinds
chips, boards, cables, screens, repair, drives), each with a table, a rack or a wall of old
monitors, an awning, lamps, and bins and trays heaped with thousands of tiny low-poly parts
drawn by Geometry Nodes instancing (one source mesh per part kind).

Provides into `CPM_parts` (plans/T03-parts.md §4): stall bodies `cpm_stall=<slot>`; bins and
trays `cpm_bin=<slot>`; instancers `cpm_part=<kind>` + `cpm_instancer` whose instances are the
parts; monitors `cpm_screen`; lamps' lights `cpm_module_light=stall`; props `cpm_prop=<kind>`.
Each stall's `work` box is left clear for the merchant (T07), except the repair merchants'
stools at their anchors.
"""
from cpm.core import layout
from . import kinds, mesh, screens, stalls


def build(ctx):
    """Build every parts stall into ctx.collection. Returns a summary dict."""
    lib = kinds.Library(ctx)
    scat = kinds.Scatter(ctx, lib)
    scr = screens.Screens(ctx)
    mats = stalls.Mats(ctx)
    origins, bins = {}, {}
    for name, s in layout.stalls_of("parts").items():
        b = stalls.StallBuilder(ctx, s, lib, scat, scr, mats)
        bins[name] = b.build()
        origins[name] = mesh.Frame(s).p(s.cx, 1.0, 0.0)
    inst = scat.finish(origins)
    out = {"stalls": len(bins), "bins": sum(len(v) for v in bins.values()), "parts": scat.count(),
           "instancers": len(inst)}
    print("[parts] %(stalls)d stalls, %(bins)d bins, %(parts)d parts in %(instancers)d instancers" % out)
    return out
