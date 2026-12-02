'use client';

import { CopyButton, CopyButtonIcon } from '@animate-ui/react/primitives/buttons/copy';
import { Effect } from '@animate-ui/react/primitives/effects/effect';
import { Tabs, TabsContent, TabsContents, TabsHighlight, TabsHighlightItem, TabsList, TabsTrigger } from '@animate-ui/react/primitives/tabs';
import { Copy01Icon, Tick02Icon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';

import { Chapter, Part } from '@/components/demonstration/chapters';
import { rise, Stagger } from '@/components/site/reveal';

const LESSONS = [
  {
    value: 'worked',
    label: 'What worked',
    items: [
      {
        title: 'Markers on everything',
        text: 'One camera gives the board, the identity, position and turn of every piece, and where the board sits in the arm’s frame. A covered square reads as covered, never as empty, so a hand over the board cannot fool the game.',
      },
      {
        title: 'Never trusting the driver',
        text: 'The driver reports success even when the arm stops short or does not move at all. Reading the pose back after every move turned those silent failures into ones the game can deal with.',
      },
      {
        title: 'Working out the wrist ahead of time',
        text: 'The closed-form model matched the arm’s own inverse kinematics to 0.035°, so the arm only tries X grips it can reach, instead of turning the wrist into its limit and stopping short.',
      },
      {
        title: 'A fake arm that behaves like the real one',
        text: 'fake_arm copies the measured speeds, gripper timing and replies of the real driver, so the game manager, the camera code and the web app were built and tested away from the lab.',
      },
      {
        title: 'Asking for help instead of guessing',
        text: 'Every problem moves the arm clear, says in plain words what to fix, and carries on from where it stopped. The robot never plays on a board the game is unsure about.',
      },
    ],
  },
  {
    value: 'didnt',
    label: 'What didn’t',
    items: [
      {
        title: 'Gripping the X by its notches',
        text: 'The grasp in our proposal closed on nothing. Closing across the flat ends of two arms works, but then the wrist has to match how each X is turned, which only the markers could tell us.',
      },
      {
        title: 'Small markers on the X’s',
        text: 'At 1280 × 720 the 15 mm markers on the X’s read about half the time in the lab. The game waits instead of misreading, which makes some turns slower.',
      },
      {
        title: 'Pointing at corners by eye',
        text: 'Teaching the board by eye was up to a centimetre off, and fitting it from the fingertip in camera pictures left 12 to 20 mm. Touching printed markers replaced both.',
      },
      {
        title: 'Moves that stop short',
        text: 'Long or low moves sometimes ended early while reporting success, once 20 cm short. Carrying pieces 15 cm up, checking every pose and returning home before retrying a failed long move made it manageable.',
      },
      {
        title: 'The camera inside WSL2',
        text: 'Passing the USB webcam through to WSL2 dropped frames. Streaming it from Windows over HTTP works, but it splits the system across two operating systems.',
      },
      {
        title: 'A board that moved',
        text: 'When the sheet shifted 4.5 cm away from the arm, the far squares ended up at the edge of where it can point straight down, and the reach test failed until the board was moved back and recalibrated.',
      },
    ],
  },
  {
    value: 'next',
    label: 'Next time',
    items: [
      {
        title: 'Fix the board in place',
        text: 'A frame or tape marks tied to the arm’s base would stop the board drifting toward the edge of the arm’s reach.',
      },
      {
        title: 'A sharper view of the X’s',
        text: 'A 1080p camera, or bigger markers on the X’s. In our synthetic tests no X marker was missed at 1080p.',
      },
      {
        title: 'Log every trial',
        text: 'Recording each pick, place and game from /game_state as it happens would give the success rates from our proposal straight from the data.',
      },
      {
        title: 'Try grasps before cutting pieces',
        text: 'We chose the X’s shape before seeing how the fingers meet it. A quick test with card cut-outs would have caught the notch problem much earlier.',
      },
      {
        title: 'One Linux machine',
        text: 'Running the camera and ROS on one Linux computer would remove the video stream from Windows and the two-step calibration it needs.',
      },
      {
        title: 'Wait for the camera before cleaning up',
        text: 'The cleanup pauses a fixed 0.4 s before reading the pieces on the board. Waiting until the camera reports them would stop it from occasionally skipping a piece.',
      },
    ],
  },
];

export const REFERENCES = [
  {
    text: 'Kinova Robotics, “KINOVA KORTEX: code examples and API documentation for the Gen3 and Gen3 lite arms (Kinova-kortex2_Gen3_G3L),” GitHub.',
    href: 'https://github.com/Kinovarobotics/Kinova-kortex2_Gen3_G3L',
    note: 'We used the Python API, kortex_api 2.6.0.post3.',
  },
  {
    text: 'YorkCFR, “kinova: Python and ROS 2 code for the Kinova Gen3 arm (kinova_gen3, kinova_gen3_interfaces),” GitHub.',
    href: 'https://github.com/YorkCFR/kinova',
    note: 'The driver every move goes through.',
  },
  {
    text: 'Open Robotics, “ROS 2 Documentation: Jazzy Jalisco.”',
    href: 'https://docs.ros.org/en/jazzy/',
  },
  {
    text: 'OpenCV, “Detection of ArUco Markers,” OpenCV 4.x tutorials.',
    href: 'https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html',
    note: 'We use the DICT_4X4_50 dictionary.',
  },
  {
    text: 'S. Garrido-Jurado, R. Muñoz-Salinas, F. J. Madrid-Cuevas and M. J. Marín-Jiménez, “Automatic generation and detection of highly reliable fiducial markers under occlusion,” Pattern Recognition, vol. 47, no. 6, pp. 2280–2292, 2014.',
    href: 'https://doi.org/10.1016/j.patcog.2014.01.005',
    note: 'The paper behind ArUco markers.',
  },
  {
    text: 'S. Russell and P. Norvig, Artificial Intelligence: A Modern Approach, 4th ed. Pearson, 2020.',
    note: 'Adversarial search and minimax.',
  },
  {
    text: 'Kinova Robotics, “ros2_kortex: ROS 2 driver for the Gen3 Kinova robot arm,” GitHub.',
    href: 'https://github.com/Kinovarobotics/ros2_kortex',
    note: 'Planned in our proposal, not used in the final build.',
  },
  {
    text: 'PickNik Robotics, “MoveIt 2 Documentation.”',
    href: 'https://moveit.picknik.ai/',
    note: 'Planned in our proposal, not used in the final build.',
  },
  {
    text: 'Animate UI, “Animate UI: animated React components,” GitHub.',
    href: 'https://github.com/imskyleen/animate-ui',
    note: 'The components this website is built from.',
  },
  {
    text: 'Vercel, “Next.js.”',
    href: 'https://nextjs.org',
  },
  {
    text: 'Unbeatabot: a robotic arm that plays tic-tac-toe. EECS 4421 project proposal, York University, October 2026.',
  },
  {
    text: 'Unbeatabot source code, GitHub.',
    href: 'https://github.com/eszain/Unbeatabot',
  },
];

export function Discussion() {
  return (
    <Chapter index={3} summary="What we would keep, what fought us, and what we would change if we started again tomorrow.">
      <Part id="lessons" label="4.1 Lessons" title="Looking back">
        <Effect {...rise}>
          <Tabs defaultValue="worked" className="flex flex-col gap-8">
            <TabsHighlight className="absolute inset-0 z-0 rounded-full bg-background shadow-sm">
              <TabsList className="flex w-fit max-w-full gap-1 self-start overflow-x-auto rounded-full bg-accent p-1">
                {LESSONS.map((group) => (
                  <TabsHighlightItem key={group.value} value={group.value}>
                    <TabsTrigger
                      value={group.value}
                      className="relative z-10 rounded-full px-4 py-1.5 text-sm whitespace-nowrap text-muted-foreground transition-colors data-[state=active]:text-foreground"
                    >
                      {group.label}
                    </TabsTrigger>
                  </TabsHighlightItem>
                ))}
              </TabsList>
            </TabsHighlight>
            <TabsContents>
              {LESSONS.map((group) => (
                <TabsContent key={group.value} value={group.value}>
                  <ul className="grid gap-x-10 gap-y-8 md:grid-cols-2">
                    {group.items.map((item, i) => (
                      <li key={item.title} className="flex gap-4">
                        <span className="font-mono text-sm text-muted-foreground tabular-nums">{String(i + 1).padStart(2, '0')}</span>
                        <div>
                          <div className="text-lg font-medium">{item.title}</div>
                          <p className="mt-1.5 leading-relaxed text-muted-foreground">{item.text}</p>
                        </div>
                      </li>
                    ))}
                  </ul>
                </TabsContent>
              ))}
            </TabsContents>
          </Tabs>
        </Effect>
      </Part>
    </Chapter>
  );
}

export function References() {
  return (
    <Chapter index={4} summary="The tools, papers and documents this project stands on.">
      <div className="mx-auto mt-14 w-full max-w-[1200px] px-5">
        <Stagger holdDelay={50} className="flex flex-col">
          {REFERENCES.map((ref, i) => {
            const citation = ref.href ? `${ref.text} ${ref.href}` : ref.text;
            return (
              <div key={ref.text} className="group flex gap-5 border-t py-5">
                <span className="w-7 shrink-0 font-mono text-sm text-muted-foreground tabular-nums">[{i + 1}]</span>
                <div className="min-w-0 flex-1">
                  <p className="leading-relaxed">{ref.text}</p>
                  {ref.href && (
                    <a
                      href={ref.href}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="mt-1 inline-block font-mono text-sm break-all text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
                    >
                      {ref.href}
                    </a>
                  )}
                  {ref.note && <p className="mt-1 text-sm text-muted-foreground">{ref.note}</p>}
                </div>
                <CopyButton
                  content={citation}
                  aria-label={`Copy reference ${i + 1}`}
                  className="flex size-8 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                >
                  <CopyButtonIcon
                    icon={<HugeiconsIcon icon={Copy01Icon} size={15} strokeWidth={2} />}
                    copiedIcon={<HugeiconsIcon icon={Tick02Icon} size={15} strokeWidth={2} />}
                  />
                </CopyButton>
              </div>
            );
          })}
        </Stagger>
      </div>
    </Chapter>
  );
}
