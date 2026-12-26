# ROS 2 Deployment Lab

## Phase 1 — Asynchronous Inference and Action Scheduling

How can a robot keep consuming actions when a single prediction takes several control cycles? This ROS 2 Humble lab separates observation, prediction and execution into three Python nodes. All tests use simulated CPU workloads. The executor records actions in memory and sends no hardware commands.

### Architecture

```mermaid
flowchart TD
    A[Observation node] -->|30 Hz topic| B[Latest observation]
    B -->|Snapshot| C[Inference service]
    C -->|Action chunk| D[FIFO buffer]
    D --> E[Execution timer]
    E --> F{Low buffer and no pending request?}
    F -->|Yes| G[Async client]
    G -->|PredictAction| C
    F -->|No| H[Wait for next tick]
```

- The subscriber keeps the latest six-joint state. Each prediction holds a reference to its starting frame while new messages arrive.
- Two worker threads and separate mutually exclusive callback groups allow observation updates during inference and serialize model calls.
- The client requests a refill before consuming an action. It tracks one pending request, times out after two seconds and checks the response ID, shape and available FIFO space.
- The default service returns 10 six-joint actions after a simulated 100 ms delay. The 50 Hz consumer still uses a threshold of 15. The buffer experiment below explicitly selects 30 actions per response.

### Experiment 1 — Buffer underflow

At 50 Hz, 15 remaining actions cover roughly 300 ms. With a 400 ms delay, requesting at 25 actions instead gave the service about 500 ms to respond.

| Simulated delay | Refill threshold | Actions consumed | Missed cycles |
|---|---:|---:|---:|
| 200 ms | 15 | 416 | 0 |
| 400 ms | 15 | 330 | 66 |
| 400 ms | 25 | 386 | 0 |

A repeat run recorded 0, 67 and 0 missed cycles respectively, reproducing the same threshold effect.

These are individual nine-second runs with 30 actions per response. Counters come from the final response log and exclude empty ticks before the first action. Timing and counts vary across runs. Zero misses measures buffer availability only. FIFO still retains stale or overlapping predictions.

### Experiment 2 — Callback concurrency

Two clients submitted requests together. At 30 Hz, observation callbacks advanced three frames during each simulated 100 ms prediction.

| Request | Snapshot | Latest frame at completion | Callback duration |
|---|---:|---:|---:|
| 1 | 0 | 3 | 100.3 ms |
| 2 | 3 | 6 | 100.7 ms |

The service callbacks did not overlap. The test checked all 120 returned values against the two starting frames.

### Reproduce

Use Ubuntu 22.04, ROS 2 Humble, Fast DDS and system Python 3.10. Run from the repository root outside Conda. Keep test domains 92, 96 and 97 isolated from other nodes.

```bash
source /opt/ros/humble/setup.bash
colcon build --packages-up-to robot_deployment --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
ros2 interface show robot_interfaces/srv/PredictAction
bash bench/day1.sh
python3 bench/day2.py
bash bench/chunks.sh 200.0 15
bash bench/chunks.sh 400.0 15
bash bench/chunks.sh 400.0 25
```

### Roadmap

- [x] Observation topics and custom interfaces
- [x] Asynchronous prediction and FIFO buffering
- [x] Concurrent observation updates and serialized inference
- [ ] Validate fixed-frequency execution at 30 Hz
- [ ] Align actions with target control steps
- [ ] Adapt the refill threshold to measured latency
- [ ] Integrate ACT and π₀.₅

---

## 第一次实验 · 2026-12-13

| 节点 | 触发条件 | 行为 |
| --- | --- | --- |
| observation_node | 30 Hz 定时器 | 向 /observation/state 发布六维状态 |
| inference_node | 收到状态 | 将各维乘以 0.5，向 /action 发布结果 |
| execution_node | 收到动作 | 打印目标值 |

第一版两个话题使用 std_msgs/msg/Float32MultiArray。输入 [10, 20, 30, 40, 50, 60] 时，预期输出 [5, 10, 15, 20, 25, 30]。

在同机三个独立进程中使用 Fast DDS 共享内存测试，推理端收到 115 条观测，执行端收到 115 条动作，数值全部符合预期。固定输入只能验证数值和接收计数，逐帧丢失和延迟需要另测。

## 实验笔记

- 定时器驱动采集，消息驱动推理。停止观测后，订阅端处理完缓存就会等待下一条消息。
- echo 会创建临时订阅端。排查无输出时，先查通信域，再查话题名、类型和 QoS，最后实际收一条消息。
- 单独的缓存实验中，连续发布编号 1 到 15 后再调度订阅回调，KEEP_LAST 深度 10 读到 6 到 15，深度 1 只读到 15。
- 若接口生成提示缺少 em 或 numpy，检查报错中的 Python 路径。退出 Conda 后用 colcon build --cmake-clean-cache --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 重新配置。

## 观测队列实验 · 2026-12-15

当时 /observation/state 使用 [RobotObservation](src/robot_interfaces/msg/RobotObservation.msg) 携带序号、采集时间和六维状态，/action 仍使用 Float32MultiArray。

在 30 Hz 输入和 100 ms 模拟推理下，订阅深度从 10 降到 1 时，回调入口的观测年龄中位数从 316.98 ms 降到 15.33 ms，处理频率均约 9.9 Hz。减少积压能让模型看到更新的状态，无法提高模型本身的吞吐量。

[复现实验和完整结果](EXPERIMENT.md) · [逐帧记录](bench/frames.csv)

以上为历史实验。复现旧版话题管线请使用提交 `b70f164`。

相关项目：[SO-ARM101 ACT](https://github.com/linx29853/soarm101-act)。本仓库独立记录通信与调度实验。
