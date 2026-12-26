# CLAUDE.md

Convex hull-based algebraic constraint for quadric (object) SLAM, IROS 2025, arXiv 2503.01254.
C++ on top of ORB-SLAM2 (GPLv3 headers), with parts of EAO-SLAM for data association.

## State of the repository

The release cannot be built alone. Missing: `include/QuadricSLAM/` and `src/QuadricSLAM/`
(the method: `MapObject`, `QuadricSolver`, `EllipsoidVertex`, `EllipsoidEdges`, `Parameters`),
`Thirdparty/` (DBoW2, g2o), `Vocabulary/`, `CMakeLists.txt` and `parameters/*.txt`
(`.gitignore` has `*.txt`), `Examples/` (also ignored), and the segmentation files.
`Dockerfile` fetches the missing parts from two public repositories at fixed commits:

- commit 1cdf165 of this repository: on `main` for one day (October 2024), then removed by the authors with a force push; also in the public fork `XiaoTYUT/revisit-quadric-slam`.
  All files present in both are identical, README apart.
- `tiev-tongji/scale-estimation-with-quadrics` 9fa2fee: earlier work of the same lab.

## Build and run

    docker build -t osrr/convexhull:demo .
    docker run --rm -v <data>:/data osrr/convexhull:demo

Variables of `docker/demo/run_demo.sh`: `SEQ` (fr1_desk, fr3_teddy, fr3_office), `OBJECTS` (0 = plain
ORB-SLAM2), `MODE` (mono, rgbd), `RATE`, `MASKS`, `OUT`. Masks: `docker/Dockerfile.masks` (GPU advised).

## Architecture

- `src/System.cc`: threads and output (`SaveMapObjectIou`, `SaveMapObjectTangentError`).
- `src/Tracking.cc`: reads `<sequence>/segmentation_txt/%06d.txt` (`DetectSegmentationOffline`), hull
  and Douglas-Peucker simplification with epsilon 3 (`getLinesFromContour`), association
  (`AssociateObjets`), quadric fit (`InitializeQuadric`).
- `src/Frame.cc`: `ReadSegDetections`, only in the monocular constructor.
- `src/Optimizer.cc`: `PoseOptimization` (joint pose estimation), local and global BA with quadric edges.
- `parameters/parameters.yaml`: read from the current folder before `main` starts.

## Points to know

- Detections with confidence < 0.95 are not used in pose optimisation or BA.
- Local mapping is not released after the global BA of a loop closure; `--build-arg FIX_LOOP=1` puts the lines back.
- In local and global BA the quadric is held fixed (`EdgeSE3EllipsoidProjPolygonOnlyPose`).
- `SaveMapObjectIou` leaves out observations with IoU <= 0.4.
- RGB-D mode does not set `mImRaw`, which the object association uses.

Build arguments `FIX_LOOP`, `FIX_THREADS`, `FIX_RGBD` (default 0) apply the patches of `docker/patches/`.
