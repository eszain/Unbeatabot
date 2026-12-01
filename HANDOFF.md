# Handoff

**Unbeatabot** (EECS 4421): a Kinova Gen3 Lite arm plays tic-tac-toe on a paper board. You are X and go first, the robot is O and plays minimax, so it never loses. A camera reads ArUco markers on the board and pieces to see your move, and the arm places its own pieces. Read `README.md` for the layout and setup, and `docs/` for what was measured on the arm.

The game works end to end on the real arm. This branch (`feature/web-app`) adds a web app so it can be played in a browser.

## What is done on this branch

- **Landing page** in `web/` (Next.js, Animate UI components), cloned from the Animate UI site and rewritten for Unbeatabot: title, how the game works, FAQ, and a button to the play page. See `web/README.md`.
- **Play page** (`/play`): connect, then check the calibration (with a recalibrate dialog), then play. Animated board, win line and particles, a score, and sounds after each turn and on a win, loss or draw.
- **Demo mode** with a pretend robot, so the whole page works with no hardware.
- **Bridge node** `web_bridge` (`ros2 launch unbeatabot unbeatabot.launch.py web:=true`): sends the game state to the page and your clicks back to the game manager. It only accepts requests from the web app's own address. It has tests.
- **Tested** by running the real game manager, `fake_arm` and the bridge in WSL, and playing a move from the browser. The calibration shown comes from the saved file.

## What is left

1. The `test_reach` test fails on `main`'s own calibration (square 7 at the edge of the arm's reach). It is not from this branch. Fix the calibration or the reach grid.
2. Try the web app with the real arm and camera (`fake:=false input:=markers`). Only `fake_arm` has been tried.
3. Recalibrating cannot be started from the page yet. The dialog only shows the terminal commands.
4. The win sound and the draw sound were not heard in a real game (the demo robot cannot lose or draw by accident). The lose sound was.
5. Play again, "who goes first" and the camera view are basic: there is no live camera picture on the page, only the board the camera reads.
6. Open a pull request for this branch, then update the root `README.md` with a web app section.
