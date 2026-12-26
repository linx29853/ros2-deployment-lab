from collections import deque
from time import monotonic

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from robot_interfaces.srv import PredictAction


class ExecutionNode(Node):
    def __init__(self):
        super().__init__('execution_node')
        self.action_buffer = deque(maxlen=50)
        self.low_watermark = self.declare_parameter('low_watermark', 15).value
        self.request_id = 0
        self.pending = None
        self.executed = 0
        self.misses = 0
        self.client = self.create_client(PredictAction, '/predict_action')
        self.timer = self.create_timer(1 / 50, self.execute_actions)

    def execute_actions(self):
        if self.pending is not None and monotonic() - self.sent_at > 2.0:
            self.pending.cancel()
            self.pending = None
            self.get_logger().warning('Prediction timed out')
        if len(self.action_buffer) <= self.low_watermark and self.pending is None:
            self.request_action()
        if self.action_buffer:
            self.last_action = self.action_buffer.popleft()  # Simulation only
            self.executed += 1
        elif self.executed:
            self.misses += 1  # Exclude startup before the first action

    def request_action(self):
        if not self.client.service_is_ready():
            return
        self.request_id += 1
        request = PredictAction.Request(request_id=self.request_id)
        self.sent_at = monotonic()
        try:
            self.pending = self.client.call_async(request)
        except Exception as exc:
            self.get_logger().error(str(exc))
            return
        self.pending.add_done_callback(self.response_callback)

    def response_callback(self, future):
        if future is not self.pending:
            return
        self.pending = None
        if future.cancelled():
            return
        try:
            response = future.result()
        except Exception as exc:
            self.get_logger().error(str(exc))
            return
        if not response.success or response.request_id != self.request_id:
            self.get_logger().warning('Prediction failed or stale', throttle_duration_sec=1.0)
            return
        data = response.actions
        before = len(self.action_buffer)
        if not data or len(data) % 6 or before + len(data) // 6 > self.action_buffer.maxlen:
            self.get_logger().error('Invalid or oversized action chunk')
            return
        self.action_buffer.extend(data[i:i + 6] for i in range(0, len(data), 6))
        self.get_logger().info(
            f'request={response.request_id} obs={response.observation_id} '
            f'rtt_ms={(monotonic() - self.sent_at)*1000:.1f} '
            f'buffer={before}->{len(self.action_buffer)} '
            f'executed={self.executed} misses={self.misses}')


def main():
    rclpy.init()
    node = ExecutionNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
