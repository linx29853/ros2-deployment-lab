from math import sin

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from robot_interfaces.msg import RobotObservation


def simulated_state(frame):
    return [10.0 * (j + 1) + sin(frame / 15 + j) for j in range(6)]


class ObservationNode(Node):
    def __init__(self):
        super().__init__('observation_node')
        self.get_logger().info('Observation Node has been started.')
        self.state_publisher = self.create_publisher(
            RobotObservation,
            '/observation/state',
            10
        )
        self.timer = self.create_timer(1.0/30.0, self.timer_callback)
        self.sequence_id = 0

    def timer_callback(self):
        msg = RobotObservation()
        msg.sequence_id = self.sequence_id
        msg.timestamp = self.get_clock().now().to_msg()
        msg.state = simulated_state(self.sequence_id)
        self.state_publisher.publish(msg)
        self.sequence_id += 1

def main():
    rclpy.init()
    node = ObservationNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
