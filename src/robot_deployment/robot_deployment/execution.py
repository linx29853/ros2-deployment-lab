import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from collections import deque

class ExecutionNode(Node):
    def __init__(self):
        super().__init__('execution_node')
        self.action_buffer = deque(maxlen=10)
        self.timer = self.create_timer(
            1.0 / 50.0,
            self.execute_actions
        )
        self.subscription = self.create_subscription(
            Float32MultiArray, 
            '/action', 
            self.action_callback, 
            10
        )

    def action_callback(self, msg):
        self.action_buffer.append(msg.data)
        self.get_logger().info(f'Received action: {msg.data}')
        self.get_logger().info(f'Action buffer: {list(self.action_buffer)}')

    def execute_actions(self):
        if self.action_buffer:
            action_to_execute = self.action_buffer.popleft()
            self.get_logger().info(f'Executing action: {action_to_execute} | Remaining buffer: {list(self.action_buffer)}')
        else:
            self.get_logger().info('No actions to execute.')

def main():
    rclpy.init()
    node = ExecutionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()