#!/usr/bin/env python3
"""Read the numbers from `shoot.py --probe` and find motion that a still cannot show.

  motion.py out/probe.json                 uses studio.heroSize for the slide limit
  motion.py out/probe.json --size 1.7      hero size in the same unit as the probe points

FAIL  sudden speed change that is not in studio.hits, contact that slides, jump at the loop seam, broken numbers
LOOK  worth a strip of frames, but it can be on purpose
Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = could not run. Plain Python, nothing to install.
"""
import argparse, json, math, statistics, sys

NEAR = 4        # frames on each side that count as "the normal amount of change here"
SPIKE = 4.0     # a jump is this many times bigger than the change around it
FLOOR = 0.06    # and at least this share of the point's top speed, so tiny ones are ignored


def sub(a, b): return [x - y for x, y in zip(a, b)]
def size(a): return math.sqrt(sum(x * x for x in a))
def dot(a, b): return sum(x * y for x, y in zip(a, b))


def spikes(change, top, cyclic):
    """Frames where the speed changes far more than in the frames before AND after."""
    n, out = len(change), []

    def side(i, sign):
        v = []
        for k in range(2, NEAR + 2):                 # skip the direct neighbour: a hit can spread over two frames
            j = i + sign * k
            if cyclic: v.append(change[j % n])
            elif 0 <= j < n: v.append(change[j])
        return statistics.median(v) if v else 0.0

    for i, c in enumerate(change):
        # A real jump fits between two frames, so at most one direct neighbour is also big. Both big: a quick but smooth start.
        smooth = all(cyclic or 0 <= j < n for j in (i - 1, i + 1)) and min(change[i - 1], change[(i + 1) % n]) > .35 * c
        if c > FLOOR * top and not smooth and c > SPIKE * max(side(i, -1), side(i, 1)):
            if out and i - out[-1][-1] <= 1: out[-1].append(i)
            else: out.append([i])
    if cyclic and len(out) > 1 and out[0][0] == 0 and out[-1][-1] == n - 1:
        out[0] = out.pop() + out[0]
    return [max(g, key=lambda i: change[i]) for g in out]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--size", type=float, help="hero size, same unit as the probe points")
    p.add_argument("--slide", type=float, default=1.0, help="allowed contact slide in %% of the hero size (default 1)")
    p.add_argument("--tolerance", type=float, default=2, help="frames a hit may be away from its listed time (default 2)")
    a = p.parse_args()
    try:
        d = json.load(open(a.file))
        fps, pts, hits, contacts = d["fps"], d["points"], list(d.get("hits") or []), d.get("contacts") or {}
    except (OSError, ValueError, KeyError) as e:
        print("ERROR: cannot read %s: %r" % (a.file, e), file=sys.stderr)
        sys.exit(2)
    if not pts:
        print("ERROR: the probe has no points", file=sys.stderr)
        sys.exit(2)
    hero, loop, dur = a.size or d.get("heroSize"), bool(d.get("loop")), d["duration"]
    fails, found = 0, []
    print("%g s, %g fps, %s, hero size %s\n" % (dur, fps, "loops" if loop else "does not loop", hero or "not given"))

    def say(ok, msg):
        nonlocal fails
        fails += ok == "FAIL"
        print("  %s  %s" % (ok, msg))

    def listed(t):
        gap = [min(abs(t - h), abs(dur - abs(t - h)) if loop else 9e9) for h in hits]
        return bool(gap) and min(gap) <= a.tolerance / fps + 1e-6

    for name, P in pts.items():
        print(name)
        if any(not isinstance(x, (int, float)) or not math.isfinite(x) for q in P for x in q):
            say("FAIL", "has a missing or infinite number")
            continue
        n = len(P) - 1                               # P[n] is the pose at t = duration
        V = [[x * fps for x in sub(P[i + 1], P[i])] for i in range(n)]
        sp = [size(v) for v in V]
        top = max(sp) if sp else 0
        if top < 1e-9:
            say("LOOK" if name not in contacts else "PASS", "never moves")
            if name not in contacts: continue
        else:
            i = sp.index(top)
            far = sum(sp) / fps
            print("        top speed %.4g per s at %.2f s, path %.4g, moving %d%% of the time" %
                  (top, i / fps, far, 100 * sum(s > .02 * top for s in sp) / n))
            # change[i] is the speed change at frame i
            change = [size(sub(V[i], V[i - 1])) if i or loop else 0.0 for i in range(n)]
            bad = []
            for i in spikes(change, top, loop):
                t = i / fps
                found.append(t)
                if loop and i == 0:
                    turn = ", and the direction turns" if dot(V[-1], V[0]) < .9 * sp[-1] * sp[0] else ""
                    say("FAIL", "motion jumps at the loop seam: speed %.4g before, %.4g after%s" % (sp[-1], sp[0], turn))
                elif not listed(t):
                    bad.append((change[i] / top, t, sp[i - 1], sp[i]))
            for share, t, b, c in sorted(bad, reverse=True)[:8]:
                say("FAIL", "sudden change at %.3f s (frame %d): speed %.4g to %.4g. Smooth it, or add %.3f to hits" %
                    (t, round(t * fps), b, c, t))
            if len(bad) > 8:
                say("FAIL", "and %d more sudden changes" % (len(bad) - 8))
            if not bad:
                say("PASS", "no unexpected sudden change")
            # shake: the change of speed flips direction frame after frame
            C = [sub(V[i], V[i - 1]) for i in range(1, n)]
            big = [(x, y) for x, y in zip(C, C[1:]) if min(size(x), size(y)) > .05 * top]
            flips = sum(dot(x, y) < -.5 * size(x) * size(y) for x, y in big)
            if flips > max(6, .15 * n):
                say("LOOK", "shakes: direction flips in %d of %d frames. Fine for an engine, wrong for a camera or a body" % (flips, n))
            if P[n] != P[0] and loop and size(sub(P[n], P[0])) > .01 * max(size(sub(q, P[0])) for q in P):
                say("LOOK", "ends %.4g away from where it started. Fine if it leaves and an identical one arrives" %
                    size(sub(P[n], P[0])))
        for k, (s, e) in enumerate(contacts.get(name, [])):
            i, j = max(0, math.ceil(s * fps - 1e-6)), min(n, math.floor(e * fps + 1e-6))
            if j <= i:
                say("FAIL", "contact %g to %g s covers no frames" % (s, e))
                continue
            Q = P[i:j + 1]
            slide = max(size(sub(x, y)) for x in Q[::max(1, len(Q) // 60)] for y in Q)
            if not hero:
                say("FAIL", "contact %g to %g s slides %.4g, but the hero size is unknown. Set studio.heroSize or --size" % (s, e, slide))
            else:
                pc = 100 * slide / hero
                say("PASS" if pc <= a.slide else "FAIL", "contact %g to %g s slides %.4g, %.2f%% of the hero (limit %g%%)" %
                    (s, e, slide, pc, a.slide))
    for name in contacts:
        if name not in pts:
            print(name)
            say("FAIL", "is in contacts, but probe never returns it")
    quiet = [h for h in hits if not any(abs(h - t) <= a.tolerance / fps + 1e-6 for t in found)]
    if quiet:
        print("hits")
        say("LOOK", "nothing measurable happens at %s s. Weak hit, or the wrong point is probed" %
            ", ".join("%.3f" % h for h in quiet[:10]))
    print("\n" + ("%d FAIL" % fails if fails else "PASS"))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
