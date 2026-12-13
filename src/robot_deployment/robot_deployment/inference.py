import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray

class InferenceNode (Node):
    def __init__(self):
        super().__init__('inference_node')
        self.publisher_ = self.create_publisher(Float32MultiArray, '/action', 10)
        self.subscription = self.create_subscription(
            Float32MultiArray, 
            '/observation/state',
            self.observation_callback, 
            10
        )

    def observation_callback(self, msg):
        self.get_logger().info(f'Received state: {msg.data}')
        action = self.predict(msg.data)
        self.publisher_.publish(Float32MultiArray(data=action))

    def predict(self, state):
        action = [s * 0.5 for s in state]
        return action

def main():
    rclpy.init()
    node = InferenceNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()