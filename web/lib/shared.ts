export const appName = 'Unbeatabot';
export const tagline = 'The tic-tac-toe robot arm that never loses';

/** The shimmer on a headline's last words: grey, then the text colour, then grey. */
export const GRADIENT = 'linear-gradient(90deg, var(--muted-foreground) 0%, var(--foreground) 50%, var(--muted-foreground) 100%)';

export const gitConfig = {
  user: 'eszain',
  repo: 'Unbeatabot',
  branch: 'main',
};

/** Where the web app finds the robot's bridge (ros2 run unbeatabot web_bridge). */
export const defaultBridgeUrl = process.env.NEXT_PUBLIC_BRIDGE_URL ?? 'http://localhost:8780';
