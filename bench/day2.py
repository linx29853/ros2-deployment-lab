"""Run after sourcing the workspace. No hardware or other nodes required."""
import os
from math import isclose
from pathlib import Path
from time import monotonic

import rclpy
from rclpy.executors import MultiThreadedExecutor
from robot_deployment.inference import InferenceNode
from robot_deployment.observation import ObservationNode, simulated_state
from robot_interfaces.srv import PredictAction


class ProbeServer(InferenceNode):
    def __init__(self):
        self.windows = {}
        super().__init__()

    def predict_callback(self, request, response):
        start = monotonic()
        result = super().predict_callback(request, response)
        self.windows[request.request_id] = (
            start, monotonic(), self.latest_observation.sequence_id)
        return result


def wait_for(condition):
    deadline = monotonic() + 5
    while not condition():
        assert monotonic() < deadline, 'ROS discovery or service timed out'
        executor.spin_once(timeout_sec=0.02)


os.environ.setdefault('ROS_DOMAIN_ID', '97')
os.environ['FASTRTPS_DEFAULT_PROFILES_FILE'] = str(Path(__file__).with_name('shm.xml').resolve())
rclpy.init()
executor = MultiThreadedExecutor(num_threads=2)
server = ProbeServer()
nodes = [server, ObservationNode(), rclpy.create_node('probe_a'), rclpy.create_node('probe_b')]
try:
    for node in nodes:
        executor.add_node(node)
    clients = [n.create_client(PredictAction, '/predict_action') for n in nodes[2:]]
    wait_for(lambda: server.latest_observation is not None and
             all(c.service_is_ready() for c in clients))
    futures = [c.call_async(PredictAction.Request(request_id=i))
               for i, c in enumerate(clients, 1)]
    wait_for(lambda: all(f.done() for f in futures))
    for i, future in enumerate(futures, 1):
        r = future.result()
        start, end, latest = server.windows[i]
        print(f'id={i} snapshot={r.observation_id} latest={latest} '
              f'duration={(end-start)*1000:.1f}ms floats={len(r.actions)}')
        assert r.success and r.request_id == i and len(r.actions) == 60
        assert latest > r.observation_id
        for k, value in enumerate(r.actions):
            step, joint = divmod(k, 6)
            expected = simulated_state(r.observation_id)[joint] * (1 - (step+1)/20)
            assert isclose(value, expected, abs_tol=1e-5)
    first, second = sorted(server.windows.values())
    assert first[1] <= second[0]
    print('PASS: concurrent observations, serialized predictions, 120 values verified')
finally:
    executor.shutdown()
    for node in nodes:
        node.destroy_node()
    rclpy.try_shutdown()
