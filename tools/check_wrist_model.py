"""Check unbeatabot.wrist against the real arm's own inverse kinematics, and map where it can point down.

    python3 tools/check_wrist_model.py [out.csv]

Run it in the ROS environment (so unbeatabot and kinova_gen3 import) with the arm on and reachable at
192.168.1.10. It only asks the arm's IK solver questions, so nothing moves and it can run while the
driver is up. For every spot on a grid and several tool heights it asks for the tool pointing straight
down, then checks:

  - joint 1 and joint 6 against the model (the yaw that puts joint 6 at 0),
  - the wrist edges: joint 6 at +-147 should be reachable and at +-151 should not.

It prints a summary and writes the grid (reachable or not, and the joints) to a CSV.
"""
import math
import sys
from types import SimpleNamespace

from kinova_gen3.utilities import DeviceConnection
from kortex_api.autogen.client_stubs.BaseClientRpc import BaseClient
from kortex_api.autogen.messages import Base_pb2

from unbeatabot.wrist import SHOULDER_OFFSET, WRIST_LIMIT, base_angle

ARM = SimpleNamespace(ip='192.168.1.10', username='admin', password='admin')
XS = [0.10 + 0.05 * i for i in range(10)]           # 0.10 to 0.55 m
YS = [-0.30 + 0.05 * i for i in range(13)]          # -0.30 to 0.30 m
ZS = [-0.05, 0.0, 0.06, 0.09, 0.20, 0.30]           # tool heights in the arm's base frame; 0.06 is the approach height over the board


def wrap(angle):
    return (angle + 180.0) % 360.0 - 180.0


def main(out_path='reach_pointing_down.csv'):
    with DeviceConnection.createTcpConnection(ARM) as router:
        base = BaseClient(router)

        def joint_angles(values):
            message = Base_pb2.JointAngles()
            for i, value in enumerate(values):
                joint = message.joint_angles.add()
                joint.joint_identifier, joint.value = i, value
            return message

        def ik(x, y, z, yaw, guess):
            """The arm's joints (-180 to 180) for the tool pointing down at x, y, z, or None."""
            data = Base_pb2.IKData()
            pose = data.cartesian_pose
            pose.x, pose.y, pose.z, pose.theta_x, pose.theta_y, pose.theta_z = x, y, z, 180.0, 0.0, yaw % 360.0
            data.guess.CopyFrom(joint_angles(guess))
            try:
                return [wrap(j.value) for j in base.ComputeInverseKinematics(data).joint_angles]
            except Exception:       # no solution inside the joint limits
                return None

        start = [j.value for j in base.GetMeasuredJointAngles().joint_angles]
        # A guess on the arm's usual pointing-down branch, so the solutions are comparable.
        seed = ik(0.40, 0.0, 0.30, 180.0 + base_angle(0.40, 0.0), start[:5] + [0.0])
        if seed is None:
            sys.exit('The arm gave no solution for pointing down at (0.40, 0, 0.30).')
        guess = [v % 360.0 for v in seed[:5]] + [0.0]

        rows, worst_j1, worst_j6, edge_bad, edge_total = [], 0.0, 0.0, 0, 0
        for z in ZS:
            for x in XS:
                for y in YS:
                    j1_model = base_angle(x, y)
                    yaw = wrap(180.0 + j1_model)                # the yaw that puts joint 6 at 0
                    solution = ik(x, y, z, yaw, guess)
                    if solution is None:
                        rows.append((x, y, z, 0, '', '', '', '', ''))
                        continue
                    worst_j1 = max(worst_j1, abs(wrap(solution[0] - j1_model)))
                    worst_j6 = max(worst_j6, abs(solution[5]))
                    for joint6, expect in ((147.0, True), (-147.0, True), (151.0, False), (-151.0, False)):
                        edge_yaw = 180.0 + solution[0] - joint6
                        found = ik(x, y, z, edge_yaw, [v % 360.0 for v in solution[:5]] + [joint6 % 360.0])
                        edge_total += 1
                        edge_bad += (found is not None) != expect
                    rows.append((x, y, z, 1, *(round(solution[i], 2) for i in (0, 1, 2, 4)),
                                 round(solution[5], 2)))

    reachable = sum(row[3] for row in rows)
    print(f'model: shoulder offset {SHOULDER_OFFSET} m, wrist limit {WRIST_LIMIT} degrees')
    print(f'{len(rows)} spots on the grid, {reachable} can point straight down')
    print(f'joint 1 differs from the model by at most {worst_j1:.3f} degrees')
    print(f'joint 6 at the predicted yaw differs from 0 by at most {worst_j6:.3f} degrees')
    print(f'wrist edges as predicted: {edge_total - edge_bad} of {edge_total}')
    with open(out_path, 'w') as f:
        f.write('x,y,z,reachable,joint1,joint2,joint3,joint5,joint6_error\n')
        for row in rows:
            f.write(','.join(str(v) for v in row) + '\n')
    print(f'wrote {out_path}')


if __name__ == '__main__':
    main(*sys.argv[1:2])
