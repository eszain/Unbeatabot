'use client';

import { HighlightText } from '@animate-ui/react/primitives/texts/highlight';
import { CpuIcon, HandGripIcon, WebcamIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';

import { Chapter, Part } from '@/components/demonstration/chapters';
import { Stagger } from '@/components/site/reveal';
import { ArrowRight01 } from '@/registry/hugeicons/arrow-right-01';

export const PILLARS = [
  {
    icon: WebcamIcon,
    name: 'See',
    text: 'Read the board and your move from one camera, and never take a hand over a square for an empty square.',
  },
  {
    icon: CpuIcon,
    name: 'Decide',
    text: 'Choose the robot’s square with minimax, so it can win or draw but never lose.',
  },
  {
    icon: HandGripIcon,
    name: 'Act',
    text: 'Pick up a soft foam piece, set it on that square without knocking the others, then check it landed.',
  },
];

/** Each change from the proposal (October) to the final build (December), with the reason for it. */
const CHANGES = [
  {
    aspect: 'Seeing your move',
    proposed: 'Part 1: you type the square, 1 to 9. Part 2, later: a webcam compares pictures of the board before and after your turn.',
    built: 'Printed ArUco markers on every square and every piece. One camera reads the whole board all the time, so playing on the real board is the main way to play. Clicking a square still works.',
    why: 'A marker says which piece is where and which way it is turned, and the robot needs exactly that to pick its own pieces up. Our first reader, which told X from O by the notches in the foam, stays as a fallback.',
  },
  {
    aspect: 'Moving the arm',
    proposed: 'Kinova’s ros2_kortex driver, with MoveIt 2 for inverse kinematics and path planning.',
    built: 'The course’s kinova_gen3 driver and straight Cartesian moves. We work out the wrist angle ourselves, in closed form.',
    why: 'Every move is a straight drop onto a spot or a carry at a fixed height, so there is nothing to plan around. What we did need was to know, before moving, which wrist turn the arm can reach.',
  },
  {
    aspect: 'Finding the board',
    proposed: 'Touch three corners of the board with the gripper and compute the nine square centres from them.',
    built: 'The camera reads the nine square markers to get the grid. Touching four or more markers with the fingertips ties the camera to the arm, and touching two to four piece tops finds the camera itself. It runs from a terminal or the web app.',
    why: 'Nothing is measured by hand, and a bumped board or camera takes minutes to redo. Corners we pointed at by eye were up to a centimetre off.',
  },
  {
    aspect: 'Where its pieces come from',
    proposed: 'A tray beside the board with a marked spot for each of the robot’s pieces.',
    built: 'The robot takes its pieces from wherever the camera sees them beside the board, choosing the one nearest its square that the wrist can grip. After each game it puts every piece back where it started.',
    why: 'There is no tray to teach or keep lined up, and the board is cleared for the next game without anyone touching it. The tray spots remain as a fallback.',
  },
  {
    aspect: 'Gripping the X',
    proposed: 'The fingers close along the X’s diagonal, into the V-shaped notches between its arms.',
    built: 'The fingers close across the flat ends of two opposite arms. Over the board the jaws open on a 45° diagonal, so they clear the pieces on the neighbouring squares.',
    why: 'In the lab, closing into the notches closed on nothing.',
  },
  {
    aspect: 'Testing without the arm',
    proposed: 'Simulate the arm in RViz or Gazebo.',
    built: 'fake_arm, a ROS node that answers the same services as the real driver, with the speeds and gripper timing we measured on the arm, and the same “done” for a move it cannot make.',
    why: 'The game, the camera code and the web app were all built against it, so lab time went to grasping and calibration.',
  },
  {
    aspect: 'Playing',
    proposed: 'A terminal where you type your move.',
    built: 'A web app with a live board, help prompts, the calibration steps and a demo mode, connected to ROS through a small HTTP bridge.',
    why: 'Anyone can play from a browser, and the demo mode needs no hardware.',
  },
  {
    aspect: 'The computer',
    proposed: 'A laptop running Ubuntu 24.04 and ROS 2 Jazzy.',
    built: 'A Windows laptop running ROS 2 Jazzy in WSL2, with the webcam streamed from Windows over HTTP.',
    why: 'Passing the USB webcam through to WSL2 dropped frames.',
  },
];

export function Introduction() {
  return (
    <Chapter
      index={0}
      summary={
        <>
          A robot arm that plays tic-tac-toe on a real board, against a person, and{' '}
          <HighlightText
            text="never loses"
            inView
            className="rounded-md px-1.5 text-foreground"
            style={{ backgroundImage: 'linear-gradient(var(--accent), var(--accent))' }}
          />
        </>
      }
    >
      <Part id="task" label="1.1 The task" title="What we set out to build">
        <div className="grid gap-10 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
          <Stagger holdDelay={110} className="flex flex-col gap-5 text-lg leading-relaxed text-muted-foreground">
            <p>
              Our project gets a <span className="text-foreground">Kinova Gen3 Lite</span> arm to play tic-tac-toe against a
              person on a real board. You put down an X. A camera across the board sees it, the robot works out its reply,
              then picks up one of its own O pieces and sets it on the square it chose.
            </p>
            <p>
              Choosing the move is the easy part. Most of the work is in everything around it: seeing the board reliably,
              knowing where the board is relative to the arm, and getting a soft foam piece onto an 11 cm square without
              knocking over the pieces already there, every time.
            </p>
            <p>
              It is a small version of a common industrial pick-and-place job, and it touches coordinate frames, inverse
              kinematics, grasping, computer vision and sharing a workspace with a person.
            </p>
          </Stagger>
          <Stagger holdDelay={130} className="flex flex-col gap-3">
            {PILLARS.map(({ icon, name, text }) => (
              <div key={name} className="flex gap-4 rounded-2xl border bg-card/30 p-5">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent">
                  <HugeiconsIcon icon={icon} size={20} strokeWidth={1.8} />
                </span>
                <div>
                  <div className="font-medium">{name}</div>
                  <p className="mt-1 text-[15px] leading-relaxed text-muted-foreground">{text}</p>
                </div>
              </div>
            ))}
          </Stagger>
        </div>
      </Part>

      <Part
        id="changes"
        label="1.2 Proposal to final"
        title="What changed, and why"
        intro="The goal stayed the same. Most of the changes came from what we measured once we had the arm, the camera and the board in front of us."
      >
        <Stagger holdDelay={70} className="flex flex-col">
          {CHANGES.map((change) => (
            <div
              key={change.aspect}
              className="grid gap-4 border-t py-8 lg:grid-cols-[11rem_minmax(0,1fr)_2.5rem_minmax(0,1.15fr)] lg:gap-6"
            >
              <div className="font-medium">{change.aspect}</div>
              <div>
                <div className="mb-1.5 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">Proposal</div>
                <p className="leading-relaxed text-muted-foreground">{change.proposed}</p>
              </div>
              <div className="hidden justify-center pt-6 text-muted-foreground lg:flex">
                <ArrowRight01 size={20} animateOnView="default-loop" />
              </div>
              <div>
                <div className="mb-1.5 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">Final</div>
                <p className="leading-relaxed">{change.built}</p>
                <p className="mt-3 text-[15px] leading-relaxed text-muted-foreground">
                  <span className="font-medium text-foreground">Why: </span>
                  {change.why}
                </p>
              </div>
            </div>
          ))}
        </Stagger>
      </Part>
    </Chapter>
  );
}
