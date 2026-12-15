# ROS 2 Deployment

用 ROS 2 Humble 和 Python 从零搭建机械臂观测、推理和执行三个节点，研究推理速度跟不上观测频率时的数据积压。当前版本使用模拟数据，执行端只打印动作，无需机械臂或 GPU。

## 第一次实验 · 2026-12-13

| 节点 | 触发条件 | 行为 |
| --- | --- | --- |
| observation_node | 30 Hz 定时器 | 向 /observation/state 发布六维状态 |
| inference_node | 收到状态 | 将各维乘以 0.5，向 /action 发布结果 |
| execution_node | 收到动作 | 打印目标值 |

第一版两个话题使用 std_msgs/msg/Float32MultiArray。输入 [10, 20, 30, 40, 50, 60] 时，预期输出 [5, 10, 15, 20, 25, 30]。

在同机三个独立进程中使用 Fast DDS 共享内存测试，推理端收到 115 条观测，执行端收到 115 条动作，数值全部符合预期。固定输入只能验证数值和接收计数，逐帧丢失和延迟需要另测。

## 复现

Ubuntu 22.04、ROS 2 Humble、系统 Python 3.10 和 colcon。在仓库根目录执行。若终端启用了 Conda，先退出该环境。

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
ros2 interface show robot_interfaces/msg/RobotObservation
```

在三个终端分别进入仓库根目录并执行下列命令中的一行。各终端使用相同的 ROS_DOMAIN_ID，建议在独立测试域运行，避免与真实控制器共享 /action。

```bash
source install/setup.bash && ros2 run robot_deployment execution
source install/setup.bash && ros2 run robot_deployment inference
source install/setup.bash && ros2 run robot_deployment observation
```

在第四个终端检查通信。用 Ctrl+C 结束频率测量。

```bash
source install/setup.bash
ros2 node list -a
ros2 topic info /observation/state --verbose
ros2 topic echo /action --once
ros2 topic hz /action
```

## 实验笔记

- 定时器驱动采集，消息驱动推理。停止观测后，订阅端处理完缓存就会等待下一条消息。
- echo 会创建临时订阅端。排查无输出时，先查通信域，再查话题名、类型和 QoS，最后实际收一条消息。
- 单独的缓存实验中，连续发布编号 1 到 15 后再调度订阅回调，KEEP_LAST 深度 10 读到 6 到 15，深度 1 只读到 15。
- 若接口生成提示缺少 em 或 numpy，检查报错中的 Python 路径。退出 Conda 后用 colcon build --cmake-clean-cache --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 重新配置。

## 观测队列实验 · 2026-12-15

当前 /observation/state 使用 [RobotObservation](src/robot_interfaces/msg/RobotObservation.msg) 携带序号、采集时间和六维状态，/action 仍使用 Float32MultiArray。

在 30 Hz 输入和 100 ms 模拟推理下，订阅深度从 10 降到 1 时，回调入口的观测年龄中位数从 316.98 ms 降到 15.33 ms，处理频率均约 9.9 Hz。减少积压能让模型看到更新的状态，无法提高模型本身的吞吐量。

[复现实验和完整结果](EXPERIMENT.md) · [逐帧记录](bench/frames.csv)

下一步研究动作缓冲区和独立定时执行。

相关项目：[SO-ARM101 ACT](https://github.com/linx29853/soarm101-act)。本仓库独立记录通信与调度实验。
