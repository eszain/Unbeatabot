# Unbeatabot web app

The browser front end for Unbeatabot: a landing page and a play page. Next.js with Animate UI components.
It started as a copy of the [Animate UI](https://animate-ui.com) landing page (imskyleen/animate-ui, `apps/v2`,
commit `a878289`), and its licence (MIT + Commons Clause) is in `LICENSE-animate-ui.md`.

## Run it

```bash
pnpm install
pnpm dev                    # http://localhost:3000
```

- **Demo:** open `/play`, choose Demo, and connect. No hardware needed.
- **Real robot:** start the game with the bridge, then choose Real robot (address `http://localhost:8780`).

  ```bash
  ros2 launch unbeatabot unbeatabot.launch.py fake:=false input:=markers web:=true
  ```

  The bridge only accepts the web app from `http://localhost:3000`. Another address is set with the
  `origins` parameter of `web_bridge`.

## Where things are

- `app/(home)`: the landing page. `app/play`: the play page.
- `components/play`: the board, the three steps and the recalibrate dialog.
- `lib/game`: the game rules (a port of `game.py`, with a self-test), the demo robot, the bridge client
  (`bridge-source.ts`) and the sounds (synthesized, no audio files).
- The bridge itself is `ros2_ws/src/unbeatabot/unbeatabot/web_bridge.py`.
