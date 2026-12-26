import time

import rclpy
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.node import Node
from robot_interfaces.msg import RobotObservation
from robot_interfaces.srv import PredictAction


class InferenceNode(Node):
    def __init__(self):
        super().__init__('inference_node')
        self.delay_ms = self.declare_parameter('delay_ms', 100.0).value
        self.chunk_size = self.declare_parameter('chunk_size', 10).value
        if self.chunk_size < 1 or self.delay_ms < 0:
            raise ValueError('Invalid chunk size or delay')
        self.obs_group = MutuallyExclusiveCallbackGroup()
        self.infer_group = MutuallyExclusiveCallbackGroup()
        self.latest_observation = None
        self.subscription = self.create_subscription(
            RobotObservation, '/observation/state', self.observation_callback, 1,
            callback_group=self.obs_group)
        self.service = self.create_service(
            PredictAction, '/predict_action', self.predict_callback,
            callback_group=self.infer_group)

    def observation_callback(self, msg):
        self.latest_observation = msg

    def predict(self, state):
        # Simulate a trajectory from the observation toward half its value.
        time.sleep(self.delay_ms / 1000)
        return [[s * (1 - 0.5 * step / self.chunk_size) for s in state]
                for step in range(1, self.chunk_size + 1)]

    def predict_callback(self, request, response):
        response.request_id = request.request_id
        # The subscriber replaces messages and never mutates this snapshot.
        obs = self.latest_observation
        if obs is None:
            return response
        response.observation_id = obs.sequence_id
        chunk = self.predict(obs.state)
        response.actions = [value for step in chunk for value in step]
        response.success = True
        return response


def main():
    rclpy.init()
    node = InferenceNode()
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()
