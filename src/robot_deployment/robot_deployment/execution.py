import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray

class ExecutionNode(Node):
    def __init__(self):
        super().__init__('execution_node')
        self.subscription = self.create_subscription(
            Float32MultiArray, 
            '/action', 
            self.action_callback, 
            10
        )

    def action_callback(self, msg):
        self.get_logger().info(f'Received action: {msg.data}')

def main():
    rclpy.init()
    node = ExecutionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()