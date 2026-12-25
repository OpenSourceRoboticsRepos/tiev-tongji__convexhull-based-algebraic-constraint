// Headless driver for TUM RGB-D sequences (replication file).
// The released repository has no executable (Examples/ is in its .gitignore).
// The loop follows Examples/Monocular/mono_tum.cc of ORB-SLAM2 and of
// tiev-tongji/scale-estimation-with-quadrics; every image is processed.
//
// run_tum <mono|rgbd> <vocabulary> <settings.yaml> <sequence> <list.txt> <rate>
//   list.txt: "time rgb_file" (mono) or "time rgb_file time depth_file" (rgbd)
//   rate:     playback rate, 1.0 = recorded speed
// Run it in the folder that holds ./parameters; results go to that folder.
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#include <opencv2/core/core.hpp>
#include <opencv2/imgcodecs.hpp>

#include "System.h"

int main(int argc, char **argv)
{
    if (argc != 7)
    {
        std::cerr << "Usage: run_tum mono|rgbd vocabulary settings sequence list rate" << std::endl;
        return 1;
    }
    const bool rgbd = std::string(argv[1]) == "rgbd";
    const std::string sequence = argv[4];
    const double rate = std::stod(argv[6]);

    std::vector<std::string> images, depths;
    std::vector<double> times;
    std::ifstream list(argv[5]);
    std::string line;
    while (std::getline(list, line))
    {
        if (line.empty() || line[0] == '#')
            continue;
        std::stringstream ss(line);
        double t = 0, td = 0;
        std::string image, depth;
        ss >> t >> image >> td >> depth;
        times.push_back(t);
        images.push_back(image);
        depths.push_back(depth);
    }

    ORB_SLAM2::System slam(argv[2], argv[3], sequence,
                           rgbd ? ORB_SLAM2::System::RGBD : ORB_SLAM2::System::MONOCULAR, false);

    size_t tracked = 0, late = 0;
    double total = 0;
    for (size_t i = 0; i < images.size(); i++)
    {
        const cv::Mat image = cv::imread(sequence + "/" + images[i], cv::IMREAD_UNCHANGED);
        if (image.empty())
        {
            std::cerr << "Failed to load " << images[i] << std::endl;
            return 1;
        }
        const auto start = std::chrono::steady_clock::now();
        if (rgbd)
            slam.TrackRGBD(image, cv::imread(sequence + "/" + depths[i], cv::IMREAD_UNCHANGED), times[i]);
        else
            slam.TrackMonocular(image, times[i]);
        const std::chrono::duration<double> spent = std::chrono::steady_clock::now() - start;
        total += spent.count();
        if (slam.GetTrackingState() == 2)  // Tracking::OK
            tracked++;
        if (i + 1 < images.size())
        {
            const std::chrono::duration<double> period((times[i + 1] - times[i]) / rate);
            if (spent < period)
                std::this_thread::sleep_for(period - spent);
            else
                late++;
        }
    }
    slam.Shutdown();
    slam.SaveKeyFrameTrajectoryTUM("KeyFrameTrajectory.txt");
    slam.SaveMapObjectIou("ObjectSIoU.txt");
    slam.SaveMapObjectTangentError("ObjectMTD.txt");
    std::cout << "[run_tum] images " << images.size() << " tracked " << tracked
              << " slower_than_period " << late
              << " mean_track_ms " << 1000.0 * total / images.size() << std::endl;
    return 0;
}
