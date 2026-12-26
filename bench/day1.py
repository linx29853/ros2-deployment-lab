"""Day 1: run in a dedicated ROS domain with only the inference server."""
from time import monotonic

import rclpy
from robot_deployment.execution import ExecutionNode
from robot_interfaces.msg import RobotObservation


class Probe(ExecutionNode):
    def response_callback(self, future):
        self.reply = future.result()
        super().response_callback(future)

    def check(self, expected_id, success):
        self.reply = None
        self.request_action()
        deadline = monotonic() + 4
        while self.reply is None and monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
        r = self.reply
        assert r is not None, 'No response'
        print(f'request={expected_id} response={r.request_id} success={r.success} '
              f'obs={r.observation_id} floats={len(r.actions)} queued={len(self.action_buffer)}')
        assert r.request_id == expected_id and r.success == success
        assert self.pending is None
        if success:
            assert r.observation_id == 42 and self.action_buffer
            assert list(self.action_buffer[-1]) == [1, 2, 3, 4, 5, 6]
        else:
            assert not r.actions and not self.action_buffer


rclpy.init()
node = Probe()
try:
    node.timer.cancel()  # Exactly two manual requests
    pub = node.create_publisher(RobotObservation, '/observation/state', 1)
    assert node.client.wait_for_service(timeout_sec=5)
    node.check(1, False)
    deadline = monotonic() + 3
    while not pub.get_subscription_count() and monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.05)
    assert pub.get_subscription_count()
    pub.publish(RobotObservation(sequence_id=42, timestamp=node.get_clock().now().to_msg(),
                                 state=[2., 4., 6., 8., 10., 12.]))
    deadline = monotonic() + 0.2
    while monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.02)
    node.check(2, True)
finally:
    node.destroy_node()
    rclpy.try_shutdown()
