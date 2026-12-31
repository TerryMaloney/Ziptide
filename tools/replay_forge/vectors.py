"""Worked examples for whoever ports the pull to C#: inputs and the exact answers the Python gives.
A port that matches all of these behaves like the tested prototype. Tolerance 1e-4."""
import random

from . import pull

R4 = lambda v: [round(x, 4) for x in v]


def export():
    sweeps, r = [], random.Random("vectors")
    for _ in range(24):
        a, b = (tuple(round(r.uniform(-2, 2), 2) for _ in range(3)) for _ in (0, 1))
        box = tuple(round(r.uniform(-1.2, 0), 2) for _ in range(3)), tuple(round(r.uniform(.1, 1.2), 2) for _ in range(3))
        rad = round(r.uniform(0, .2), 2)
        t = pull.sweep_hit(a, b, rad, box)
        sweeps.append(dict(a=a, b=b, radius=rad, boxMin=box[0], boxMax=box[1], hitT=None if t is None else round(t, 6)))
    picks = []
    for scen in ("standing", "walls", "contested", "owned_target", "seated"):
        for seed in range(3):
            w, _, _, target, _ = pull.build(scen, seed, pull.TUNING)
            hand = w.hand_pos["R"] = tuple(R4(w.hand_pos["R"]))
            for it in w.items:
                it.pos, it.r = tuple(R4(it.pos)), round(it.r, 4)
            w.solids = {k: tuple(tuple(R4(c)) for c in v) for k, v in w.solids.items()}
            yaw, pitch = pull.angles_to(hand, w.by_id(target).pos)
            for off in (0.0, 2.0, 7.0):
                d = tuple(R4(pull.aim_dir(yaw + off, pitch)))
                picks.append(dict(scenario=scen, seed=seed, hand=hand, aim=d,
                                  items=[dict(id=i.id, pos=i.pos, radius=i.r, owned=i.owner is not None) for i in w.items] if off == 0 else "same as previous",
                                  solids={k: dict(min=v[0], max=v[1]) for k, v in w.solids.items()} if off == 0 else "same as previous",
                                  ray=pull.choose_ray(w, hand, d, None), coneFresh=pull.choose_cone(w, hand, d, {}),
                                  arcLiftForTarget=(lambda p: None if p is None else p[1])(w.route_for(w.by_id(target), hand)), target=target))
    return dict(schema="ziptide.pull_vectors/1", tolerance=1e-4, tuning={k: pull.TUNING[k] for k in
                ("cone", "lookback", "flight", "catch_r", "early", "dwell", "lifts", "owned_blocks")},
                rangeMetres=pull.RANGE, nearMetres=pull.NEAR, sweepSphereBox=sweeps, choose=picks)
