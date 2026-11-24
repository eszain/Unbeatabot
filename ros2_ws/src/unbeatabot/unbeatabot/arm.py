"""Pick-and-place on the Kinova arm through the kinova_gen3 node's services.

Services used: /home, /set_tool, /get_tool, /set_gripper, /get_gripper
(kinova_gen3_interfaces). The real arm runs `kinova_gen3_node`; at home run
`ros2 run unbeatabot fake_arm`, which serves the same services.

The game manager only uses the methods below. Positions come from
config/calibration.yaml and grasp settings from config/grasp.yaml.
"""


class Arm:

    def __init__(self):
        """Create a node with clients for the kinova_gen3 services and load the config."""
        raise NotImplementedError

    def pick(self, shape, spot):
        """Pick up the `shape` ('X' or 'O') token from tray spot `spot` (0-based).

        Approach straight down from approach_height, close, then check /get_gripper.
        If the fingers closed all the way (missed grasp), retry once.
        Return True when the token is held, False after the second miss.
        """
        raise NotImplementedError

    def place(self, shape, square):
        """Lower the held `shape` token onto `square` (1-9), open, and lift clear. Return True on success."""
        raise NotImplementedError

    def park(self):
        """Move clear of the board so the player can reach over it."""
        raise NotImplementedError
