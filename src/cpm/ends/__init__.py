"""ends (T04): the two ends of the alley. Where it opens at x = 0 onto a cross street in the rain
(the road, kerbs, sidewalks, the buildings across the street, a traffic signal, street lamps and
vehicles passing both ways with their lights) and where it ends at x = 96 in the nightclub VELVET
OHM (its front, the glowing doorway pulsing to a slow beat, its big neon sign, speakers, a rope
line for the queue, a camera over the door). Also the market's own sign over the mouth,
NIGHTWIRE MARKET. These are what the film's traffic and club sounds come from.

`build(ctx)` builds everything into `CPM_ends`, every name `ends.<...>`. Parts: `street`,
`traffic`, `club`, `neon` (lettering, the market sign and the club sign); shared pieces `kit`
(mesh accumulator, lights, clear zones), `tex` (pixel textures) and `mats` (the material cache).

Tags it sets (core.scene.TAGS): cpm_road on the road; cpm_vehicle=<lane> on each vehicle;
cpm_club=front|entrance|sign; cpm_neon and cpm_slot=market_sign|club_sign on the two signs'
lettering (other neon of its own carries cpm_neon only); cpm_prop=<kind> on props;
cpm_module_light=vehicle|door|window|street|sign_spill on its lights.
"""
from . import club, neon, street, traffic


def build(ctx):
    street.build(ctx)
    traffic.build(ctx)
    neon.market_sign(ctx)
    club.build(ctx)
