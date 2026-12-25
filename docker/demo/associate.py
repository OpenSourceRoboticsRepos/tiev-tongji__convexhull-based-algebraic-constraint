"""Pair the RGB and depth lists of a TUM sequence (within 20 ms).

With a third argument (folder of the segmentation files 000000.txt ..., numbered as in
rgb.txt), the files are renumbered to follow the images that are kept.
"""
import os
import sys


def read(path):
    """Return [(time, file)] of a TUM list."""
    with open(path) as stream:
        rows = [line.split() for line in stream if line.strip() and line[0] != "#"]
    return [(float(row[0]), row[1]) for row in rows]


def main():
    colour, depth = read(sys.argv[1]), read(sys.argv[2])
    kept = 0
    for index, (time, name) in enumerate(colour):
        best = min(depth, key=lambda item: abs(item[0] - time))
        if abs(best[0] - time) < 0.02:
            print("%.6f %s %.6f %s" % (time, name, best[0], best[1]))
            if len(sys.argv) > 3 and index != kept:
                # kept < index, so the target was already moved or belongs to a skipped image
                os.replace("%s/%06d.txt" % (sys.argv[3], index), "%s/%06d.txt" % (sys.argv[3], kept))
            kept += 1


if __name__ == "__main__":
    main()
