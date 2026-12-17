import rclpy
from rclpy.node import Node
from robot_interfaces.msg import RobotObservation
from robot_interfaces.srv import PredictAction

class InferenceNode (Node):
    def __init__(self):
        super().__init__('inference_node')
        self.subscription = self.create_subscription(
            RobotObservation, 
            '/observation/state',
            self.observation_callback, 
            10
        )
        self.client = self.create_client(
            PredictAction,
            '/predict_action'
        )
        self.latest_observation = None

    def observation_callback(self, msg):
        self.latest_observation = msg

    def predict(self, state):
        action = [s * 0.5 for s in state]
        return action

    def predict_callback(self, request, response):
    # 1. 将请求编号写入响应
        response.request_id = request.request_id
    # 2. 判断当前是否已有观测数据,如果没有，返回无法响应,如果有，获取最新观测的帧编号
        if not self.latest_observation:
            response.success = False
            self.get_logger().warn('No observation data available for prediction.')
            return response
        else:
            response.observation_id = self.latest_observation.sequence_id
            action = self.predict(self.latest_observation.state)
            response.actions = action
            response.success = True
            self.get_logger().info(f'Predicted action for request {request.request_id}: {action}')
            return response

def main():
    rclpy.init()
    node = InferenceNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()