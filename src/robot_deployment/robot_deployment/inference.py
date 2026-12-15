import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from rclpy.time import Time
from robot_interfaces.msg import RobotObservation
from time import perf_counter, sleep

class InferenceNode (Node):
    def __init__(self):
        super().__init__('inference_node')
        self.delay = self.declare_parameter("delay_ms", 0.0).value / 1000
        depth = self.declare_parameter("depth", 10).value
        self.publisher_ = self.create_publisher(Float32MultiArray, '/action', 10)
        self.subscription = self.create_subscription(
            RobotObservation,
            '/observation/state',
            self.observation_callback,
            depth
        )

    def observation_callback(self, msg):
        current_time = self.get_clock().now()
        duration = current_time - Time.from_msg(msg.timestamp)
        latency_ms = duration.nanoseconds / 1e6

        start = perf_counter()
        action = self.predict(msg.state)
        end = perf_counter()
        finish_time = self.get_clock().now()

        inference_time_ms = (end - start) * 1000
        delay_ms = (finish_time - Time.from_msg(msg.timestamp)).nanoseconds / 1e6
        self.publisher_.publish(Float32MultiArray(data=action))
        self.get_logger().info(f'Frame: {msg.sequence_id} | Age: {latency_ms:.2f} ms | Inference: {inference_time_ms:.2f} ms | Total: {delay_ms:.2f} ms')

    def predict(self, state):
        if self.delay > 0:
            sleep(self.delay)
        action = [s * 0.5 for s in state]
        return action

def main():
    rclpy.init()
    node = InferenceNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()