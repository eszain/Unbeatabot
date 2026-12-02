'use client';

import { CodeRow, CodeSection, CodeStack, Snippet } from '@/components/demonstration/code-section';
import { ARM_MOVES, CAMERA_READS, GAME_LOGIC, ROBOT_DECIDES } from '@/lib/code-samples';

export function GameLogic() {
  return (
    <CodeSection
      id="game"
      heading={{
        label: '2.3 The game',
        title: 'Tic-tac-toe in',
        gradient: 'a few lines',
        intro: 'The whole game is plain Python with no robot in it: a board is nine characters, and the rules fit on a screen.',
      }}
    >
      <CodeRow
        eyebrow="game.py"
        notes={[
          {
            title: 'A board is a string',
            text: 'Nine characters, one per square, read row by row: a space for empty, X or O for a piece. Squares are numbered 1 to 9, so the string "X   O    " is an X in the top-left corner and an O in the middle.',
          },
          {
            title: 'Eight ways to win',
            text: 'Three rows, three columns and two diagonals, written once as LINES. winner() walks through them and returns X or O as soon as three matching squares line up, or nothing at all.',
          },
          {
            title: 'Every legal move',
            text: 'legal_moves() lists the empty squares. Both the robot and the web page use it to know what is allowed, so an occupied square can never be played.',
          },
          {
            title: 'Scored, then chosen',
            text: '_score() plays a position out to the end and returns +1, 0 or -1, and best_move() takes the square with the highest score. lru_cache remembers every position it has already worked out.',
          },
          {
            title: 'Tested without hardware',
            text: 'Because it is plain Python with no ROS in it, the same file runs in the unit tests, in a terminal and on the robot. The web demo uses a line-by-line TypeScript copy of it.',
          },
        ]}
      >
        <Snippet file="game.py" code={GAME_LOGIC} duration={7000} />
      </CodeRow>
    </CodeSection>
  );
}

export function CameraReads() {
  return (
    <CodeSection
      id="camera"
      heading={{
        label: '2.4 The eyes',
        title: 'How the camera',
        gradient: 'reads the board',
        intro: 'Every square and every piece carries a printed marker. The camera finds them, and the board is whatever markers are hidden.',
      }}
    >
      <CodeStack
        eyebrow="markers.py"
        notes={[
          {
            title: 'Hidden marker, piece on it',
            text: 'Each square has its own marker. When a piece covers it, the piece carries a marker of its own on top, and its ID says whether it is an X or an O. read_board() puts that shape on the square it covers.',
          },
          {
            title: 'Covered is not empty',
            text: 'A hand or the arm hides a marker too. A square that is hidden but has no piece marker on it is marked "?" and is never read as empty, so the robot does not play onto a square it cannot see.',
          },
          {
            title: 'Wait until it is still',
            text: 'MarkerWatcher only accepts a move once the board has stayed the same for a moment, and exactly one new piece of yours is on it. Two at once, or a hand in the way, and it waits.',
          },
        ]}
      >
        <Snippet file="markers.py" code={CAMERA_READS} duration={8000} />
      </CodeStack>
    </CodeSection>
  );
}

export function RobotDecides() {
  return (
    <CodeSection
      id="robot"
      heading={{
        label: '2.6 The arm',
        title: 'How the robot',
        gradient: 'decides and moves',
        intro: 'Choosing the square is one line. Getting a piece onto it, to the millimetre, is where the care goes.',
      }}
    >
      <CodeRow
        eyebrow="Deciding"
        notes={[
          {
            title: 'Check the camera first',
            text: 'Before the robot plans anything, the game compares its own record of the board with what the camera sees. If they disagree, the game stops and asks you to fix the board rather than play on a wrong one.',
          },
          {
            title: 'Ask minimax',
            text: 'best_move() from game.py returns the square. That is the only decision the robot makes: everything after it is about carrying out the move.',
          },
          {
            title: 'Pick, then place',
            text: 'The arm picks up one of its pieces and places it on the target. If either step fails, it moves clear and asks for help with a message that says which one went wrong.',
          },
        ]}
      >
        <Snippet file="game_manager.py" code={ROBOT_DECIDES} duration={6500} />
      </CodeRow>

      <CodeRow
        flip
        eyebrow="Moving"
        notes={[
          {
            title: 'Above, down, act, up',
            text: 'The arm travels above the target at a safe height, comes straight down in two steps, closes or opens the gripper, and goes back up the same way. Straight lines keep it clear of the other pieces.',
          },
          {
            title: 'Always lift clear',
            text: 'The lift happens even if the gripper step failed, so the arm is never left low over the board where it could knock a piece.',
          },
          {
            title: 'Never trust a move',
            text: 'The driver says "done" even when the arm aborts partway. So after every move the code reads the pose back and checks it is within a centimetre of where it was sent. A miss is treated as a failure.',
          },
        ]}
      >
        <Snippet file="arm.py" code={ARM_MOVES} duration={7500} />
      </CodeRow>
    </CodeSection>
  );
}
