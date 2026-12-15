# 30 Hz 观测与慢推理实验

在仓库根目录内退出 Conda，使用系统 Python 和 ROS 2 Humble。

    source /opt/ros/humble/setup.bash
    colcon build --build-base build/bench --install-base install/bench --symlink-install --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
    bash bench/run.sh

四组并发，各自启动三个独立进程，用 Fast DDS 共享内存，域 84–87。请确保这些域没有其他节点。脚本会更新 bench/frames.csv。统计窗口为各组首条推理日志后 [6,12) 秒。输出列为组别、全程推理条数、全程正确动作数、窗口条数、推理 Hz、Age 中位数、Age P95、推理中位数、Total 中位数、前六个序号、窗口内跳帧比例。时间单位 ms。Total 截止推理完成，不含动作发布与执行。模拟延迟由 sleep 产生。停止发布后可能继续消耗队列，尾段不纳入统计。

组 | 延迟 ms | 深度 | Hz | Age 中位数 | Age P95 | Total 中位数
---|---|---|---|---|---|---
A|0|10|30.00|0.19|0.33|0.23
B|100|10|9.90|316.98|330.47|417.17
C|100|1|9.91|15.33|29.75|115.49
D|100|100|9.90|3316.77|3330.12|3416.96
