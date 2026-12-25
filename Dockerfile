# Image for "Convex Hull-based Algebraic Constraint for Visual Quadric SLAM"
# (IROS 2025). CPU only, no display needed.
#
# The current main branch lacks some files that it needs to build. This image does not
# contain copies of them in the repository; they are downloaded during the build, at fixed commits:
#   - QuadricSLAM/ (map objects, quadric solver, g2o edges), Thirdparty/ and Vocabulary/:
#     the authors' first commit in this same repository (1cdf165, 13 October 2024). It is no
#     longer in a branch, but GitHub still serves it. All its other sources are identical.
#   - Thirdparty CMakeLists, class names, t-test table and TUM settings: tiev-tongji/scale-estimation-with-quadrics
#   - CMakeLists.txt and the executable: written for this image (docker/)
#
# Build:  docker build -t convexhull:demo .
# Run:    see docker/demo/run_demo.sh and docker/REPLICATION_LOG.md
FROM ubuntu:18.04
ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake git ca-certificates curl pkg-config \
      libopencv-dev libopencv-contrib-dev libeigen3-dev libpcl-dev \
      libglew-dev libgl1-mesa-dev libboost-dev python3 python3-numpy \
 && rm -rf /var/lib/apt/lists/*

RUN git clone -q --depth 1 -b v0.6 https://github.com/stevenlovegrove/Pangolin.git /tmp/pangolin \
 && mkdir /tmp/pangolin/build && cd /tmp/pangolin/build \
 && cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_PANGOLIN_PYTHON=OFF \
 && make -j2 install && ldconfig && rm -rf /tmp/pangolin

ARG METHOD_REPO=https://github.com/tiev-tongji/convexhull-based-algebraic-constraint.git
ARG METHOD_COMMIT=1cdf16581833c9b0e916f81cfd43eaf5576cfb00
ARG LAB_COMMIT=9fa2fee
WORKDIR /opt/convexhull
COPY src src
COPY include include
COPY parameters parameters
COPY cmake_modules cmake_modules
RUN git init -q /tmp/method \
 && git -C /tmp/method fetch -q --depth 1 "$METHOD_REPO" "$METHOD_COMMIT" \
 && git -C /tmp/method checkout -q FETCH_HEAD \
 && git clone -q https://github.com/tiev-tongji/scale-estimation-with-quadrics.git /tmp/lab \
 && git -C /tmp/lab checkout -q "$LAB_COMMIT" \
 && cp -r /tmp/method/src/QuadricSLAM src/ \
 && cp -r /tmp/method/include/QuadricSLAM include/ \
 && cp -r /tmp/method/Thirdparty . \
 && mkdir Vocabulary && cp /tmp/method/Vocabulary/ORBvoc.bin Vocabulary/ \
 && cp /tmp/lab/Thirdparty/DBoW2/CMakeLists.txt Thirdparty/DBoW2/ \
 && cp /tmp/lab/Thirdparty/g2o/CMakeLists.txt Thirdparty/g2o/ \
 && sed -i 's/-march=native//g' Thirdparty/DBoW2/CMakeLists.txt Thirdparty/g2o/CMakeLists.txt \
 && cp /tmp/lab/parameters/coco_classes.txt /tmp/lab/parameters/object_size_prior.txt /tmp/lab/parameters/t_test.txt parameters/ \
 && mkdir settings && cp /tmp/lab/Examples/Monocular/TUM*.yaml settings/ \
 && rm -rf /tmp/method /tmp/lab \
 && for lib in DBoW2 g2o; do \
      mkdir -p Thirdparty/$lib/build && cd Thirdparty/$lib/build \
      && cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2 && cd /opt/convexhull || exit 1; \
    done

COPY docker/CMakeLists.txt CMakeLists.txt
COPY docker/run_tum.cc docker/run_tum.cc
COPY docker/patches docker/patches
# Three optional changes, all off by default (the code stays as released):
#   FIX_LOOP=1  puts back three lines of ORB-SLAM2 that RunGlobalBundleAdjustment lacks. Without
#               them local mapping stays stopped after the first loop closure.
#   FIX_THREADS=1  the mapping thread takes the map lock while it changes the objects, and local
#               BA leaves out a key frame that was added after it started. Without this the
#               program sometimes ends with a segmentation fault.
#   FIX_RGBD=1  gives the RGB-D mode the colour image and the segmentation. Without it this mode
#               ends with a segmentation fault at the first key frame with objects.
ARG FIX_LOOP=0
ARG FIX_THREADS=0
ARG FIX_RGBD=0
RUN if [ "$FIX_LOOP" = 1 ]; then patch -p1 < docker/patches/loop_release.patch; fi \
 && if [ "$FIX_THREADS" = 1 ]; then patch -p1 < docker/patches/object_threads.patch; fi \
 && if [ "$FIX_RGBD" = 1 ]; then patch -p1 < docker/patches/rgbd_objects.patch; fi \
 && mkdir build && cd build && cmake .. && make -j2

COPY docker/demo docker/demo
RUN useradd -m demo && mkdir /data && chown demo:demo /data
USER demo
CMD ["bash", "docker/demo/run_demo.sh"]
