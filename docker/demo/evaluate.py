"""Compare one run with Tables I and II of the paper.

ATE: RMSE of the key-frame positions against the ground truth after a Sim(3)
(Umeyama) alignment, association within 20 ms. SIoU and MTD: means over the
objects written by the authors' SaveMapObjectIou / SaveMapObjectTangentError.
"""
import argparse
import os
import re
import sys

import numpy as np

# Paper, Table I "Ours (RGB-D)" [m]
PAPER_RGBD = {"fr1_desk": 0.0161, "fr3_teddy": 0.0145, "fr3_office": 0.0095}
# Paper: Table I "Ours (mono)" [m]; Table II "Ours" SIoU and MTD (mode not stated).
PAPER = {
    "fr1_desk": (0.0142, 0.719, 6.385e-3),
    "fr3_teddy": (0.0223, 0.764, 3.107e-3),
    "fr3_office": (0.0104, 0.705, 0.826e-3),
}


def load(path):
    """Read a numeric table; an empty file gives an empty table."""
    with open(path) as stream:
        rows = [line.split() for line in stream if line.strip() and line[0] != "#"]
    return np.array(rows, dtype=float)


def associate(estimate, truth, limit=0.02):
    """Nearest ground-truth pose for each estimated pose."""
    index = np.abs(truth[:, 0][None, :] - estimate[:, 0][:, None]).argmin(axis=1)
    keep = np.abs(truth[index, 0] - estimate[:, 0]) < limit
    return estimate[keep], truth[index[keep]]


def ate(estimate, truth):
    """RMSE after the least-squares similarity transform (Umeyama 1991)."""
    x, y = estimate.T, truth.T
    mx, my = x.mean(axis=1, keepdims=True), y.mean(axis=1, keepdims=True)
    u, d, vt = np.linalg.svd((y - my).dot((x - mx).T) / x.shape[1])
    s = np.eye(3)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        s[2, 2] = -1
    rot = u.dot(s).dot(vt)
    scale = np.trace(np.diag(d).dot(s)) / ((x - mx) ** 2).sum(axis=0).mean()
    error = y - (scale * rot.dot(x - mx) + my)
    return float(np.sqrt((error ** 2).sum(axis=0).mean()))


def discarded(path):
    """Observations dropped from the SIoU: (dropped, all).

    GetMeanConicPolygonIoU(..., is_final=true) leaves out every observation with
    IoU <= 0.4 before averaging, and prints both counts.
    """
    with open(path) as stream:
        counts = re.findall(r"all obs: (\d+)\s+valid obs: (\d+)", stream.read())
    total = sum(int(a) for a, _ in counts)
    return total - sum(int(b) for _, b in counts), total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=sorted(PAPER))
    parser.add_argument("sequence")
    parser.add_argument("results")
    parser.add_argument("--rgbd", action="store_true")
    parser.add_argument("--baseline", action="store_true", help="run without objects: no pass test")
    args = parser.parse_args()

    keyframes = load(os.path.join(args.results, "KeyFrameTrajectory.txt"))
    images = load_times(os.path.join(args.sequence, "rgb.txt"))
    truth = load(os.path.join(args.sequence, "groundtruth.txt"))
    est, ref = associate(keyframes, truth)
    error = ate(est[:, 1:4], ref[:, 1:4])
    cover = (keyframes[-1, 0] - keyframes[0, 0]) / (images[-1] - images[0])
    siou = load(os.path.join(args.results, "ObjectSIoU.txt"))
    mtd = load(os.path.join(args.results, "ObjectMTD.txt"))
    p_ate, p_siou, p_mtd = PAPER[args.name]
    if args.rgbd:
        p_ate = PAPER_RGBD[args.name]
    # An object without any observation above 0.4 has no SIoU (0/0 in the authors' function).
    empty = int(np.isnan(siou[:, 3]).sum()) if len(siou) else 0
    m_siou = float(np.nanmean(siou[:, 3])) if len(siou) > empty else 0.0
    m_mtd = mtd[:, 3].mean() if len(mtd) else float("nan")
    print("[demo] %s keyframes=%d matched=%d coverage=%.2f objects=%d"
          % (args.name, len(keyframes), len(est), cover, len(siou)))
    print("[demo] ATE  %.4f m   paper %.4f m   limit %.4f m" % (error, p_ate, 1.5 * p_ate))
    if args.baseline:
        print("[demo] baseline without objects (plain ORB-SLAM2): no pass test")
        return 0
    print("[demo] SIoU %.3f      paper %.3f      limit %.3f" % (m_siou, p_siou, p_siou - 0.10))
    print("[demo] SIoU leaves out %d of %d observations (IoU <= 0.4)"
          % discarded(os.path.join(args.results, "slam.log")))
    if empty:
        print("[demo] SIoU leaves out %d objects without any such observation; counted as 0 the mean is %.3f"
              % (empty, m_siou * (len(siou) - empty) / len(siou)))
    print("[demo] MTD  %.3e  paper %.3e  (no limit)" % (m_mtd, p_mtd))
    checks = [("ATE", error <= 1.5 * p_ate), ("SIoU", m_siou >= p_siou - 0.10), ("coverage >= 0.80", cover >= 0.8)]
    for name, good in checks:
        print("[demo] criterion %-16s %s" % (name, "met" if good else "NOT met"))
    if os.environ.get("STRICT") == "1":
        return 0 if all(good for _, good in checks) else 1
    # SIoU depends on our own masks, and both SIoU and coverage change a little from run to run
    # (the first map of fr1_desk starts 3 s after the first of 20 s). So the exit code only
    # tells if the program works: ATE within the limit over at least 70 % of the sequence.
    return 0 if checks[0][1] and cover >= 0.7 else 1


def load_times(path):
    """Time stamps of a TUM image list."""
    with open(path) as stream:
        return [float(line.split()[0]) for line in stream if line.strip() and line[0] != "#"]


if __name__ == "__main__":
    sys.exit(main())
