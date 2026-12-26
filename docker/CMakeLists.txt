# Replication file: the released repository has no CMakeLists.txt (its .gitignore
# excludes *.txt). Adapted from the one of the same lab's earlier
# tiev-tongji/scale-estimation-with-quadrics; without -march=native.
cmake_minimum_required(VERSION 3.10)
project(ORB_SLAM2 CXX)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_STANDARD 14)
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -O3 -w")
add_definitions(-DCOMPILEDWITHC11)

list(APPEND CMAKE_MODULE_PATH ${PROJECT_SOURCE_DIR}/cmake_modules)
find_package(OpenCV 3 REQUIRED)
find_package(Eigen3 3.1.0 REQUIRED)
find_package(Pangolin REQUIRED)
find_package(PCL REQUIRED COMPONENTS common)
find_package(Threads REQUIRED)

include_directories(${PROJECT_SOURCE_DIR} ${PROJECT_SOURCE_DIR}/include
  ${EIGEN3_INCLUDE_DIR} ${Pangolin_INCLUDE_DIRS} ${PCL_INCLUDE_DIRS})

file(GLOB SLAM_SOURCES src/*.cc src/QuadricSLAM/*.cc src/utils/*.cc)
add_library(${PROJECT_NAME} SHARED ${SLAM_SOURCES})
target_link_libraries(${PROJECT_NAME} ${OpenCV_LIBS} ${Pangolin_LIBRARIES} ${PCL_LIBRARIES}
  ${PROJECT_SOURCE_DIR}/Thirdparty/DBoW2/lib/libDBoW2.so
  ${PROJECT_SOURCE_DIR}/Thirdparty/g2o/lib/libg2o.so Threads::Threads)

add_executable(run_tum docker/run_tum.cc)
target_link_libraries(run_tum ${PROJECT_NAME})
