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
replication_files: CLAUDE.md, Dockerfile, .dockerignore, docker/CMakeLists.txt, docker/run_tum.cc, docker/Dockerfile.masks, docker/make_masks.py, docker/patches/, docker/demo/
base_image: ubuntu:18.04 (masks image python:3.10-slim-bookworm)
gpu_required: "no (optional, only to make masks for other sequences)"
data: "TUM RGB-D fr1_desk (344 MB), fr3_teddy (1.2 GB), fr3_long_office_household (1.5 GB); masks made by us with pretrained YOLOv8x and SAM ViT-B"
demo: "monocular quadric SLAM on TUM fr1_desk with bundled masks; ATE and SIoU against Tables I and II"
run_command: "docker build -t convexhull:demo . && docker run --rm --user $(id -u):$(id -g) -v $PWD/data:/data convexhull:demo"
result: partial
result_detail: "Medians, our masks, ATE and SIoU (paper). Released code, mono: fr1_desk 0.0133 m, 0.627 (0.0142, 0.719); fr3_office 0.0126 m, 0.650 (0.0104, 0.705); fr3_teddy fails (1 of 5 runs within the limits). With three small patches, mono: 0.0130, 0.0099 and 0.0160 m (fr3_teddy: 3 of 5 runs within the limits); RGB-D: 0.0171, 0.0094 and 0.0241 m (0.0161, 0.0095, 0.0145), fr3_teddy above the limit"
fixes: "method module, Thirdparty and vocabulary downloaded from the authors' first commit; build file and executable written; TUM settings, class names and t-test table from the lab's earlier repository; masks generated; -march=native removed; headless run"
image_size: 2.07 GB (masks image 5.55 GB)
build_minutes: 18
work_minutes: 145
date: "2026-12-26"
---

# Replication log

## Summary

The current `main` lacks the `QuadricSLAM` module, its libraries, the build file, the executable and the segmentation input. The module is in the authors' first commit of the same repository. With it, a build file, a small driver and our own masks, the monocular system builds and runs.

- **fr1_desk and fr3_office**: the trajectory error is within our limit (1.5 x the paper), and SIoU is 0.06 to 0.09 lower than in the paper.
- **fr3_teddy**: SIoU is near the paper, but the trajectories of the released code differ a lot from run to run (0.011 to 0.52 m), and the program sometimes crashes. With three small patches there was no crash and the median is within the limits, but 2 of 5 runs still had a large error.
- **RGB-D**: the released code crashes at the first key frame with objects. With the patches it runs. The errors of fr1_desk and fr3_office are near those of the paper; fr3_teddy is above our limit.

We did **not** see a gain over the same program without objects.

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

Repeated on a second computer (16 threads, shared; container limited to 2 CPUs and 24 GB, no GPU for SLAM). The masks of fr3_teddy and fr3_office were made there with an RTX 3090 (531 s for 2409 images, 574 s for 2585). All runs with playback rate 0.5.

**A correction first.** On the first computer the image lacked `parameters/t_test.txt`. The program does not complain, but without this table most of the t-test, one of the three data association strategies, is switched off. This was our mistake. All results below have the table, except where noted.

Released code, monocular, with objects:

| Sequence | ATE, runs (m) | Median | Paper | SIoU, runs | Median | Paper | Coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fr1_desk | 0.0126, 0.0133, 0.0142 | 0.0133 | 0.0142 | 0.647, 0.617, 0.627 | 0.627 | 0.719 | 0.87 to 0.88 |
| fr3_office | 0.0109, 0.0157, 0.0126 | 0.0126 | 0.0104 | 0.661, 0.635, 0.650 | 0.650 | 0.705 | 0.86 to 0.89 |
| fr3_teddy | 0.5159, 0.2184, 0.0464, crash, 0.0140 | 0.2184 | 0.0223 | 0.706, 0.741, 0.745, crash, 0.757 | 0.741 | 0.764 | 0.63, 0.99, 0.99, crash, 1.00 |

fr1_desk and fr3_office meet the criterion, fr3_teddy does not. More runs with a diagnostic build (same code, with debug symbols):

- fr3_office: 0.0089 and 0.0098 m.
- fr3_teddy: 0.0194, 0.0196 and 0.0109 m and two crashes. Two others, made before the image had a valid `masks/mask.png`, also crashed. Together: 5 crashes in 12 runs, and 4 runs within the limits.

With the three patches of this branch (`FIX_LOOP=1`, `FIX_THREADS=1`, `FIX_RGBD=1`):

| Sequence, mode | ATE, runs (m) | Median | Paper | SIoU, runs | Median | Paper (mode not stated) | Coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fr1_desk, mono | 0.0130, 0.0148, 0.0122 | 0.0130 | 0.0142 | 0.648, 0.668, 0.599 | 0.648 | 0.719 | 0.88 |
| fr3_office, mono | 0.0099, 0.0099, 0.0101, 0.0094, 0.0114 | 0.0099 | 0.0104 | 0.658, 0.662, 0.666, 0.681, 0.631 | 0.662 | 0.705 | 0.99 to 1.00 |
| fr3_teddy, mono | 0.0138, 0.0196, 0.0812, 0.0160, 0.6608 | 0.0160 | 0.0223 | 0.758, 0.772, 0.676, 0.739, 0.689 | 0.739 | 0.764 | 0.99 to 1.00 |
| fr1_desk, RGB-D | 0.0173, 0.0171, 0.0169 | 0.0171 | 0.0161 | 0.654, 0.653, 0.678 | 0.654 | 0.719 | 0.88 to 0.95 |
| fr3_office, RGB-D | 0.0099, 0.0093, 0.0094 | 0.0094 | 0.0095 | 0.651, 0.652, 0.672 | 0.652 | 0.705 | 0.92 to 1.00 |
| fr3_teddy, RGB-D | 0.0278, 0.0241, 0.0085 | **0.0241** (limit 0.0218) | 0.0145 | 0.774, 0.746, 0.769 | 0.769 | 0.764 | 0.94 to 0.98 |

All rows meet the criterion except fr3_teddy in RGB-D mode. On fr3_teddy, mono, two single runs of five do not.

**Earlier versions of the patches.** The check in `Optimizer.cc` (finding 2) was first missing and then incomplete. The runs of those versions are not in the table:

| Version | Sequence, mode | ATE, runs (m) |
| --- | --- | --- |
| no check, no RGB-D patch | fr1_desk, mono | 0.0139, 0.0126, 0.0142 |
| no check, no RGB-D patch | fr3_teddy, mono | 0.4837, 0.5628, 0.0123, 0.0142, 0.0168 |
| no check | fr1_desk, RGB-D | 0.0180, 0.0164, 0.0180 |
| no check | fr3_teddy, RGB-D | 0.0257, crash, crash |
| incomplete check | fr3_teddy, mono | 0.0279, 0.0123, 0.0228, 0.0106, 0.0114 |
| incomplete check | fr3_office, mono | 0.0110, 0.6763, 1.6236 |
| incomplete check | fr1_desk, RGB-D | 0.0188, 0.0187, 0.0181 |
| incomplete check | fr3_office, RGB-D | 0.0095 |
| incomplete check | fr3_teddy, RGB-D | 0.0081, 0.0093, 0.0183 |

So the patches remove the crashes and the stopped mapping, but not the spread on fr3_teddy. With so few runs, small differences between versions mean nothing.

Released code without objects (empty detections, plain ORB-SLAM2 in the same program):

| Sequence, mode | ATE, runs (m) | Median | Paper, ORB-SLAM2 |
| --- | --- | --- | --- |
| fr1_desk, mono | 0.0132, 0.0145, 0.0147 | 0.0145 | 0.0146 |
| fr3_office, mono | 0.0110, 0.0104, 0.0118 | 0.0110 | 0.0141 |
| fr3_teddy, mono | 0.0150, 0.0140, 0.0144 | 0.0144 | 0.0505 |
| fr1_desk, RGB-D | 0.0173 | | 0.0171 |

We see no clear gain from the objects. On fr3_teddy the runs without objects are more regular than those with objects. (On the first computer the runs without objects gave about 0.72 m there; we do not know why.)

A second evaluation program, written apart (interpolated ground truth, quaternion method for the alignment), gives the same ATE within 0.0002 m for every trajectory we compared.

### SIoU

Eq. 13 of the paper is the IoU between the reprojected conic and the segmentation **contour**. The released function (`MapObject::GetMeanConicPolygonIoU`) differs in three points:

- it uses the simplified convex hull, not the contour;
- in the final report it leaves out every observation with IoU <= 0.4;
- it replaces the ellipse by a polygon with 10 corners.

If no observation of an object is above 0.4, the function returns "not a number" (0/0). Our script first gave no mean SIoU in this case. Now it leaves these objects out and also prints the mean with 0 for them. In the three fr3_office runs above, 2, 5 and 0 objects are left out; with 0 for them the SIoU is 0.644, 0.552 and 0.650.

We computed SIoU again from the saved quadrics, poses and masks, with our own projection. With hull and filter we get 0.665 (authors' function 0.645) for one fr1_desk run and 0.753, 0.769, 0.777 (0.742, 0.758, 0.772) for three fr3_teddy runs. For two fr3_office runs of the released code we get 0.675 and 0.657 (0.664, 0.649). Without the filter the values of these runs are 0.002 to 0.035 lower. But in a run with a bad trajectory (0.23 m) the filter hides the problem: 0.757 with it, 0.454 without. With the contour the values are 0.653 (fr1_desk), 0.696 to 0.709 (fr3_teddy) and 0.648, 0.637 (fr3_office). So on fr3_teddy the choice between hull and contour matters by about 0.06. We do not know which one Table II uses.

## Findings in the code

1. **Mapping stops after a loop closure.** `RunGlobalBundleAdjustment` calls `mpLocalMapper->RequestStop()` and never `Release()`. ORB-SLAM2 (`LoopClosing.cc:739-743`) and the lab's 2022 repository have three more lines there (`InformNewBigChange()`, `Release()`, a message). We looked for another place that releases the mapper after the global BA and found none, and the paper says that loop closure was enabled. The program prints "Local Mapping STOP" without "RELEASE", and no key frame is added afterwards. In 12 runs with objects that closed a loop without the lines, the key frames cover 0.49 to 0.63 (three runs of fr3_teddy) and 0.85 to 0.89 (nine of fr3_office) of the sequence. In 23 runs with them: 0.92 to 1.00. Patch: `docker/patches/loop_release.patch`.
2. **Two threads use the same objects without a common lock.**
   - Three backtraces of the monocular crash show the same place: the tracking thread reads the point set of an object (`mspAssociatedMP`) in `ComputeProjectRectFrame` while the mapping thread changes it. With the map lock in the three object functions of `LocalMapping.cc`, 0 of 23 monocular fr3_teddy runs crashed (5 of 12 without), and 0 of 12 of fr3_office (1 of 9 without, same backtrace).
   - In the RGB-D mode, 2 of 3 fr3_teddy runs still crashed in `LocalBundleAdjustment`: an object gets an observation from a key frame that was added after the optimisation problem was built, so its vertex does not exist. The global BA already checks this ("the second condition is crucial!"). With a check, 0 of 10 RGB-D runs of fr3_teddy and fr3_office crashed. The check needs both conditions, `mnId<=maxKFid` and an existing vertex: the numbers above `maxKFid` belong to map points, so a newer key frame can have the number of a point. Our first check had only the second condition; 2 of 3 fr3_office runs with it had errors above 0.6 m, and 0 of 5 with the final one. We did not prove that this was the cause.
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

## Reviewer note (main session, 2026-12-26)

- The ATE of 27 runs on fr1_desk and fr3_teddy was computed again from the key frame trajectories with separate code: it agrees within 0.0003 m with the tables. The fr3_office trajectories were not computed again.
- The first version of this log had results without `parameters/t_test.txt` (our mistake), an fr3_teddy baseline of 0.72 m that is not repeated, and an unknown cause for the crashes. The tables above replace them.
- The activity list of the upstream repository shows that commit 1cdf165 was on `main` for one day (13 to 14 October 2024) and was then removed with force pushes. The authors may have done this on purpose, so the pull request is **on hold** until the user decides, and no image may be published.
- The result stays **partial**.
