"""Drive the arm by hand through the Kinova driver's ROS services, one command at a time.

Start the driver first (lab laptop): ros2 run kinova_gen3 kinova_gen3_node --ip 192.168.1.10
Then, in the ROS environment, with a hand on the e-stop:

    python3 tools/arm_cli.py read                      tool pose, joints, gripper
    python3 tools/arm_cli.py home                      /home (always first from the folded rest pose)
    python3 tools/arm_cli.py tool x y z tx ty tz       /set_tool, then report where it really ended
    python3 tools/arm_cli.py grip VALUE                /set_gripper (0 open, 1 closed), wait until the fingers stop

Pointing straight down is tx ty = 180 0. tz is the wrist yaw: 175 closes the fingers along the arm's x,
-95 along its y (README, "Current state"). The driver answers True even when the arm refuses a move, so
`tool` reads the pose back and prints how far from the target it ended.

Guard: `tool` refuses a target below KFLOOR (metres, default 0.25) or more than 0.5 m from where the
tool is now, unless KFORCE=1. Lower the floor on purpose for each low move, e.g. KFLOOR=-0.005 for a grasp.
"""
import math
import os
import sys
import time

import rclpy
from kinova_gen3_interfaces.srv import GetGripper, GetJoints, GetTool, SetGripper, SetTool, Status

FLOOR = float(os.environ.get('KFLOOR', '0.25'))


def main():
    rclpy.init()
    node = rclpy.create_node('arm_cli')
    clients = {n: node.create_client(s, n) for n, s in
               [('get_tool', GetTool), ('get_joints', GetJoints), ('get_gripper', GetGripper),
                ('set_tool', SetTool), ('home', Status), ('set_gripper', SetGripper)]}
    for c in clients.values():
        if not c.wait_for_service(5):
            sys.exit(f'/{c.srv_name} is not there: is the driver running?')

    def call(name, req, timeout=60):
        f = clients[name].call_async(req)
        rclpy.spin_until_future_complete(node, f, timeout_sec=timeout)
        if f.result() is None:
            sys.exit(f'/{name} did not answer in {timeout} s')
        return f.result()

    def tool():
        t = call('get_tool', GetTool.Request())
        return [t.x, t.y, t.z, t.theta_x, t.theta_y, t.theta_z]

    def show(label):
        joints = ' '.join(f'{v:8.2f}' for v in call('get_joints', GetJoints.Request()).joints)
        print(f'{label}: tool {" ".join(f"{v:8.3f}" for v in tool())}   joints {joints}')

    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'read':
        show('now')
        print(f'gripper {call("get_gripper", GetGripper.Request()).value:.4f}')
    elif cmd == 'home':
        t0 = time.monotonic()
        call('home', Status.Request())
        time.sleep(0.5)
        show(f'home after {time.monotonic() - t0:.1f} s')
    elif cmd == 'tool' and len(sys.argv) == 8:
        target = [float(v) for v in sys.argv[2:8]]
        here = tool()
        if os.environ.get('KFORCE') != '1':
            if target[2] < FLOOR:
                sys.exit(f'refusing z={target[2]:.3f} below the floor {FLOOR} (set KFLOOR to go lower)')
            if math.dist(here[:3], target[:3]) > 0.5:
                sys.exit('refusing a move longer than 0.5 m')
        t0 = time.monotonic()
        call('set_tool', SetTool.Request(x=target[0], y=target[1], z=target[2],
                                         theta_x=target[3], theta_y=target[4], theta_z=target[5]))
        took = time.monotonic() - t0
        time.sleep(0.5)
        after = tool()
        err = math.dist(after[:3], target[:3])
        print(f'moved {math.dist(here[:3], after[:3]) * 100:.1f} cm in {took:.1f} s, '
              f'ended {err * 1000:.1f} mm from the target')
        if err > 0.005:     # an abort: a long move straight past the base stopped 20 cm short
            sys.exit(f'STOPPED SHORT: {err * 1000:.0f} mm from the target (the driver still said True)')
    elif cmd == 'grip' and len(sys.argv) == 3:
        call('set_gripper', SetGripper.Request(value=float(sys.argv[2])))
        last, steady, t0 = None, 0, time.monotonic()
        while steady < 4 and time.monotonic() - t0 < 8:     # /set_gripper returns before the fingers stop
            time.sleep(0.15)
            now = call('get_gripper', GetGripper.Request()).value
            steady = steady + 1 if last is not None and abs(now - last) < 0.003 else 0
            last = now
        print(f'gripper {last:.4f} after {time.monotonic() - t0:.1f} s')
    else:
        sys.exit(__doc__)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
