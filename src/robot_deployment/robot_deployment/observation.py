import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray

class ObservationNode(Node):
    def __init__(self):
        super().__init__('observation_node')
        self.get_logger().info('Observation Node has been started.')
        self.state_publisher = self.create_publisher(
            Float32MultiArray,
            '/observation/state',
            10
        )
        self.timer = self.create_timer(1.0/30.0, self.timer_callback)

    def timer_callback(self):
        msg = Float32MultiArray()
        msg.data = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0]
        self.state_publisher.publish(msg)

        
def main():
    rclpy.init()
    node=ObservationNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
