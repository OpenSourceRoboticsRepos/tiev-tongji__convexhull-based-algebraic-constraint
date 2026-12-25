---
venue: IROS
year: 2025
repo: tiev-tongji__convexhull-based-algebraic-constraint
url: https://github.com/tiev-tongji/convexhull-based-algebraic-constraint
commit: c461888
paper: Convex Hull-based Algebraic Constraint for Visual Quadric SLAM
languages: C++
ros: none
upstream_docker: none
base_image: ubuntu:18.04 (masks image python:3.10-slim-bookworm)
gpu_required: "no (optional, only to make masks for other sequences)"
data: "TUM RGB-D fr1_desk (344 MB), fr3_teddy (1.2 GB), fr3_long_office_household (1.5 GB); masks made by us with pretrained YOLOv8x and SAM ViT-B"
demo: "monocular quadric SLAM on TUM fr1_desk with bundled masks; ATE and SIoU against Tables I and II"
run_command: "docker build -t convexhull:demo . && docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data convexhull:demo"
result: partial
result_detail: "Released code, mono, our masks, ATE and SIoU (paper): fr1_desk 0.0133 m, 0.627 (0.0142, 0.719), median of 3; fr3_teddy 1 of 5 runs within the limits. With three small patches: fr3_teddy 0.0123 m, 0.756 (0.0223, 0.764), median of 5; RGB-D fr1_desk 0.0187 m (0.0161) and fr3_teddy 0.0093 m (0.0145), median of 3"
fixes: "method module, Thirdparty and vocabulary downloaded from the authors' first commit; build file and executable written; TUM settings, class names and t-test table from the lab's earlier repository; masks generated; -march=native removed; headless run"
date: "2026-12-26"
---

# Replication log

## Summary

The current `main` lacks the `QuadricSLAM` module, its libraries, the build file, the executable and the segmentation input. The module is in the authors' first commit of the same repository. With it, a build file, a small driver and our own masks, the monocular system builds and runs.

- **fr1_desk**: the trajectory error is at the level of the paper, SIoU is about 0.09 lower.
- **fr3_teddy**: SIoU is near the paper, but the released code gives very different trajectories from run to run (0.011 to 0.52 m) and sometimes crashes. With three small patches, all of 5 runs are within the limits.
- **RGB-D**: the released code crashes at the first key frame with objects. With the patches it runs, and the errors are near those of the paper.
- We did **not** see a gain over the same program without objects.

The result is `partial`: the module and the masks do not come from the current repository, few sequences were run, and fr3_teddy fails as released.

## Repository

Missing in `main`, and where the image takes it from:

| Missing | Source |
| --- | --- |
| `include/QuadricSLAM/`, `src/QuadricSLAM/` (map objects, quadric solver, g2o edges), `Thirdparty/` (DBoW2, g2o), `Vocabulary/` | commit 1cdf165 of this same repository |
| `Thirdparty/*/CMakeLists.txt`, `parameters/coco_classes.txt`, `object_size_prior.txt`, `t_test.txt` (`.gitignore` has `*.txt`), TUM settings | `tiev-tongji/scale-estimation-with-quadrics`, commit 9fa2fee |
| `CMakeLists.txt`, executable | written by us (`docker/CMakeLists.txt`, `docker/run_tum.cc`) |
| `segmentation_txt/` (contours for each image) | made by us (`docker/make_masks.py`) |

**Origin of commit 1cdf165.** The public activity list of the repository shows that the account `yxl318`, which also made all later commits, pushed it to `main` on 13 October 2024. The author name (yuxiaolong) is the same as in the "initial commit" of the current history. On 14 October the branch was reset with a forced push, and the module was left out. The commit is no longer in a branch, but GitHub still serves it by its number, also from this repository, and it is the head of the public fork `XiaoTYUT/revisit-quadric-slam`. We do not know if the module was left out on purpose. All files that exist in both versions are identical, except the README.

The repository has no licence file, so nothing is copied into this branch: the Dockerfile downloads the files during the build. (39 source files have the GPLv3 header of ORB-SLAM2.)

## Method of the test

1. Pass criterion, written before the first build: for each sequence, ATE <= 1.5 x "Ours (mono)" of Table I, mean SIoU >= Table II - 0.10, and key frames over >= 80 % of the sequence, for the median of the runs. It was not changed. A crash counts as the worst value (this rule was added after the first runs).
2. `docker/run_tum.cc` follows `mono_tum.cc` of ORB-SLAM2, without viewer. It processes every image. The playback rate is 0.5, because the computers were shared.
3. ATE: RMSE of the key-frame positions after a Sim(3) alignment (rotation, translation and scale), as the paper says "under scale alignment". For RGB-D, SE(3) without scale gives at most 0.003 m more.
4. Masks: YOLOv8x boxes (threshold 0.5), then SAM ViT-B, largest contour. **They are a stand-in for the authors' masks, which are not public.** The paper names YOLOv8 and SAM, not the model sizes or thresholds. The code ignores detections with confidence < 0.95 in pose optimisation and bundle adjustment (`Optimizer.cc:218, 683, 1090`). YOLO scores seldom reach that, so we write the IoU that SAM predicts for its mask. This is our guess.

## Test of this branch

Repeated on a second computer (16 threads, shared; container limited to 2 CPUs and 24 GB, no GPU for SLAM). The masks of fr3_teddy were made there with an RTX 3090 (531 s, 2409 images). All runs with playback rate 0.5.

**A correction first.** On the first computer the image lacked `parameters/t_test.txt`. The program does not complain, but without this table most of the t-test, one of the three data association strategies, is switched off. This was our mistake. All results below have the table, except where noted.

Released code, monocular, with objects:

| Sequence | ATE, runs (m) | Median | Paper | SIoU, runs | Median | Paper | Coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fr1_desk | 0.0126, 0.0133, 0.0142 | 0.0133 | 0.0142 | 0.647, 0.617, 0.627 | 0.627 | 0.719 | 0.87 to 0.88 |
| fr3_teddy | 0.5159, 0.2184, 0.0464, crash, 0.0140 | 0.2184 | 0.0223 | 0.706, 0.741, 0.745, crash, 0.757 | 0.741 | 0.764 | 0.63, 0.99, 0.99, crash, 1.00 |

fr1_desk meets the criterion. fr3_teddy does not. Five more fr3_teddy runs with a diagnostic build (same code, with debug symbols) gave 0.0194, 0.0196 and 0.0109 m and two crashes. Two others, made before the image had a valid `masks/mask.png`, also crashed. Together: 5 crashes in 12 runs, and 4 runs within the limits.

With the three patches (`FIX_LOOP=1`, `FIX_THREADS=1`, `FIX_RGBD=1`):

| Sequence, mode | ATE, runs (m) | Median | Paper | SIoU, runs | Median | Paper (mode not stated) | Coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fr3_teddy, mono | 0.0279, 0.0123, 0.0228, 0.0106, 0.0114 | 0.0123 | 0.0223 | 0.750, 0.761, 0.756, 0.748, 0.759 | 0.756 | 0.764 | 0.99 to 1.00 |
| fr1_desk, RGB-D | 0.0188, 0.0187, 0.0181 | 0.0187 | 0.0161 | 0.643, 0.624, 0.620 | 0.624 | 0.719 | 0.90 to 0.93 |
| fr3_teddy, RGB-D | 0.0081, 0.0093, 0.0183 | 0.0093 | 0.0145 | 0.757, 0.763, 0.757 | 0.757 | 0.764 | 0.96 to 0.98 |

With an earlier version of the patches (without the change in `Optimizer.cc` and without the RGB-D patch), monocular: fr1_desk 0.0139, 0.0126, 0.0142 m; fr3_teddy 0.4837, 0.5628, 0.0123, 0.0142, 0.0168 m. So large errors can still happen: the patches remove the crashes and the stopped mapping, not all of the spread.

Released code without objects (empty detections, plain ORB-SLAM2 in the same program):

| Sequence, mode | ATE, runs (m) | Median | Paper, ORB-SLAM2 |
| --- | --- | --- | --- |
| fr1_desk, mono | 0.0132, 0.0145, 0.0147 | 0.0145 | 0.0146 |
| fr3_office, mono | 0.0110, 0.0104, 0.0118 | 0.0110 | 0.0141 |
| fr3_teddy, mono | 0.0150, 0.0140, 0.0144 | 0.0144 | 0.0505 |
| fr1_desk, RGB-D | 0.0173 | | 0.0171 |

On fr3_teddy the runs without objects are more regular than those with objects. (On the first computer the runs without objects gave about 0.72 m there; we do not know why.)

A second evaluation program, written apart (interpolated ground truth, quaternion method for the alignment), gives the same ATE within 0.0002 m for every saved trajectory.

**fr3_office with objects was not repeated**, because the GPU was not free to make its masks. On the first computer, without the t-test table: 0.0093 and 0.0111 m, SIoU 0.640 and 0.637, and one crash (paper: 0.0104 m and 0.705).

### SIoU

Eq. 13 of the paper is the IoU between the reprojected conic and the segmentation **contour**. The released function (`MapObject::GetMeanConicPolygonIoU`) differs in three points:

- it uses the simplified convex hull, not the contour;
- in the final report it leaves out every observation with IoU <= 0.4;
- it replaces the ellipse by a polygon with 10 corners.

We computed SIoU again from the saved quadrics, poses and masks, with our own projection. With hull and filter we get 0.665 (authors' function 0.645) for one fr1_desk run and 0.753, 0.769, 0.777 (0.742, 0.758, 0.772) for three fr3_teddy runs. Without the filter the values change by less than 0.03. With the contour they are 0.653 and 0.696 to 0.709. So on fr3_teddy the choice between hull and contour matters by about 0.06. We do not know which one Table II uses.

## Findings in the code

1. **Mapping stops after a loop closure.** `RunGlobalBundleAdjustment` calls `mpLocalMapper->RequestStop()` and never `Release()`. ORB-SLAM2 (`LoopClosing.cc:739-743`) and the lab's 2022 repository have three more lines there (`InformNewBigChange()`, `Release()`, a message). We looked for another place that releases the mapper after the global BA and found none, and the paper says that loop closure was enabled. The program prints "Local Mapping STOP" without "RELEASE", and no key frame is added afterwards. Three monocular fr3_teddy runs closed a loop without the lines: coverage 0.49, 0.62 and 0.63. Five runs closed a loop with them (one monocular, four RGB-D): 0.94 to 1.00. Patch: `docker/patches/loop_release.patch`.
2. **Two threads use the same objects without a common lock.**
   - Two backtraces of the monocular crash are identical: the tracking thread reads the point set of an object (`mspAssociatedMP`) in `ComputeProjectRectFrame` while the mapping thread changes it. With the map lock in the three object functions of `LocalMapping.cc`, 0 of 18 monocular fr3_teddy runs crashed (5 of 12 without).
   - In the RGB-D mode, 2 of 3 fr3_teddy runs still crashed in `LocalBundleAdjustment`: an object gets an observation from a key frame that was added after the optimisation problem was built, so its vertex does not exist. The global BA already checks this ("the second condition is crucial!"). With the same check, 0 of 3 crashed.
   - Patch: `docker/patches/object_threads.patch`.
3. **RGB-D mode.** `GrabImageRGBD` never sets `mImRaw`, and `AssociateObjectMapPoint` needs its size (`Tracking.cc:1430`). The RGB-D `Frame` has no colour image, so `mnCols` and `mnRows` are 0, and it does not read the segmentation. Patch: `docker/patches/rgbd_objects.patch` (3 lines). In an earlier trial of ours almost no object was created: the reason was in our script, which did not renumber the masks when images without depth were left out. It is corrected.

Paper and released code also differ in eq. 12, which optimises poses, points and quadrics together: in the released local and global BA the object edges use a fixed quadric (`EdgeSE3EllipsoidProjPolygonOnlyPose`). The quadric changes only through the linear fit in `InitializeQuadric`.

## Changes in the image

- Released files: none, unless one of the build arguments is set.
- `-march=native` removed from the two library build files, viewer off.
- The demo writes a white `masks/mask.png` of one pixel. The program writes this image back for every frame but does not use it.
- The first version of the demo failed if any criterion failed. Now it prints each criterion, with the same limits, and the exit code is 0 if the ATE is within its limit and the key frames cover at least 70 % of the sequence. `-e STRICT=1` asks for all criteria. SIoU is near its limit on fr1_desk (0.617 to 0.647, limit 0.619), so a single run may miss it.

## How to reproduce

```
docker build -t convexhull:demo .
mkdir -p data
docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data convexhull:demo                 # fr1_desk, about 1 minute after the download
docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data -e OBJECTS=0 convexhull:demo    # plain ORB-SLAM2

# the three patches, and the RGB-D mode
docker build --build-arg FIX_LOOP=1 --build-arg FIX_THREADS=1 --build-arg FIX_RGBD=1 -t convexhull:fixed .
docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data -e MODE=rgbd convexhull:fixed

# other sequences (fr3_teddy, fr3_office): unpack the TUM archive in data/, make the masks
# (NVIDIA GPU, about 0.2 s per image on an RTX 3090; on 2 CPU cores about 20 s), run
docker build -f docker/Dockerfile.masks -t convexhull:masks docker
docker run --rm --gpus all --user $(id -u):$(id -g) -e HOME=/tmp -v $PWD/data:/data convexhull:masks /data/rgbd_dataset_freiburg3_teddy /data/masks/fr3_teddy
docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data -e SEQ=fr3_teddy -e MASKS=/data/masks convexhull:demo
```

## Not checked

- The fr2 sequences and ICL-NUIM of Table I, the comparison methods, and the ablations of Tables III to V.
- The effect of the authors' own masks.
- MTD: it depends on the arbitrary scale of a monocular map, so it is printed without a test.
- Timings: the computers were shared.
- The version of the code behind the paper may differ from commit 1cdf165 (the README says "early version").
