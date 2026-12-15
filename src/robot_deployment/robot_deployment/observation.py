import rclpy
from rclpy.node import Node
from robot_interfaces.msg import RobotObservation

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
        msg.state = [10., 20., 30., 40., 50., 60.]
        self.state_publisher.publish(msg)
        self.sequence_id += 1

def main():
    rclpy.init()
    node=ObservationNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
