# Unbeatabot: 7-minute presentation script

Plan: 3 min introduction and video, 2 min method, 1 min results, 1 min discussion, then questions.
The lines are written to be said aloud at a relaxed pace (about 150 words a minute). Split them between
speakers wherever you like.

Use the short demonstration page (`/demonstration`) as the visual aid. Its chapter bar matches the
sections below, so scroll to each chapter as you reach it.

| Time | Part | On screen |
|---|---|---|
| 0:00 to 1:00 | Introduction | Page top, then "See, decide, act" and "What changed" |
| 1:00 to 3:00 | Video | The video, full screen |
| 3:00 to 5:00 | Method | Method chapter: the architecture diagram |
| 5:00 to 6:00 | Results | Results chapter: the board and the four numbers |
| 6:00 to 7:00 | Discussion | Discussion chapter: the three cards |

---

## 0:00 to 1:00 Introduction

**Show:** top of the page, then scroll to "See, decide, act" and "What changed".

> Hi, we're [names]. Our project is Unbeatabot: a Kinova Gen3 Lite arm that plays tic-tac-toe against a
> person on a real board, and never loses.
>
> Choosing the move is the easy part. The work is everything around it. The robot has to see the board and
> your move, know where the board is relative to its own arm, and set a soft foam piece on an 11 centimetre
> square without knocking over the others. So we split the job in three: see, decide, act. A camera reads the
> board. Minimax picks the square. The arm places the piece.
>
> Our proposal had the player type their move, and planned the arm's paths with MoveIt. Four things changed
> once we had the arm. Every square and piece now carries a printed marker that the camera reads. We dropped
> MoveIt, because every move is a straight drop or carry. The camera finds the board, instead of us touching
> three corners. And we grip the X across the flat ends of its arms, because closing into its notches closed
> on nothing. Here is how that looks on the real arm.

---

## 1:00 to 3:00 Video

**Show:** the video, full screen. No script: talk over it in your own words. If it runs longer than about
100 seconds, play it at 1.5 times speed or trim it, so you finish by 3:00.

---

## 3:00 to 5:00 Method

**Show:** the Method chapter, on the architecture diagram.

> Here is how it fits together. Each box is its own ROS 2 program. On the top row, the camera feeds
> marker_input, which reads the ArUco markers and publishes the board. game_manager is the state machine: it
> runs the turn loop, picks the move with minimax, and publishes the whole game as one message that the web
> app only draws. On the bottom row, arm.py turns "pick this piece, place it on square 5" into moves, and they
> go through the course's kinova_gen3 driver to the arm. fake_arm answers the same calls with timing we
> measured on the real arm, so we could build the game and the web app away from the lab.
>
> Three technical points. First, the camera. A marker sits on top of a piece, 2 to 3 centimetres above the
> board, and the camera is 31 centimetres up, so the marker appears too far out. At 38 centimetres from the
> camera's axis, an X marker looks 3 centimetres off: a quarter of a square. We correct it using the camera's
> position, which we find by touching a few piece tops with the gripper, then take the point on the camera's
> ray at the marker's height.
>
> Second, the wrist. With the gripper pointing straight down, two joint angles follow from where the tool is
> and how the gripper is turned. An X can be gripped at four turns, 90 degrees apart, and our code picks the
> one the wrist can reach. Our closed-form wrist angle matched the arm's own inverse kinematics to 0.035
> degrees.
>
> Third, we never trust the driver. It reports success even when the arm stops short, so after every move we
> read the pose back and treat anything more than 1 centimetre off as a failure.

---

## 5:00 to 6:00 Results

**Show:** the Results chapter: the board playing itself, then the four numbers.

> For results, here is exactly what we did and did not do.
>
> We checked the decision-making by simulation. We played minimax against every possible line of play, 642
> games: 457 wins and 185 draws for the robot, and no losses. That was in software, not on the real arm. It
> shows the decision never loses, not that the whole system never fails.
>
> On the real arm we measured the parts. The camera read all 13 board markers in every one of 20 frames at
> 720p, though the small X markers read only about half the time. Five timed moves ended between 2 and 17
> millimetres from their target. After a game, the cleanup put back 8 of 8 pieces.
>
> Our proposal also set targets for picks, full games and camera reads. We did not log counted trials for
> those, so we do not claim a success rate. That is the first thing we would fix.

---

## 6:00 to 7:00 Discussion

**Show:** the Discussion chapter: the three cards.

> What worked. Markers on everything: one camera gives the board, every piece, and where the board sits in the
> arm's frame. Never trusting the driver, because reading the pose back caught moves that stopped short. And
> the fake arm, which let us build the game and the web app away from the lab.
>
> What didn't. Gripping the X by its notches. Small markers on the X, which read about half the time at 720p,
> so some turns are slower. And a board that shifted 4.5 centimetres, which pushed the far squares to the edge
> of the arm's reach until we moved it back.
>
> Next time, we would log every trial from the start, so the success rates come straight from the data. We
> would use a 1080p camera or bigger markers on the X. We would run everything on one Linux machine, so no
> video stream from Windows into WSL2. And we would test grasps with card cut-outs before choosing the piece
> shapes.
>
> Thank you. We're happy to take questions.

---

# Sample questions and answers

Keep answers to two or three sentences. If you do not know, say so and say how you would find out.

## The result

**Did you play 642 games on the robot?**
No. The 642 games are a simulation: minimax against every possible line of play, in software. On the real
arm we ran whole games and measured the parts, but we did not count trials.

**So how do you know the robot never loses on the real table?**
We know its decision never loses, from the exhaustive check. On the table, the risk is the system seeing or
moving wrongly, so before every move the game checks that the camera agrees with its own record, and any
disagreement stops the robot and asks for help rather than playing on a wrong board.

**Why are three of your proposal targets still pending?**
We ran out of time to run and count repeated trials, and we did not log each pick, place and game as it
happened. We would rather say that than quote a number we did not measure. Logging from the game's state
messages from the start is the fix.

**How accurate is the placement?**
Five timed moves ended 2 to 17 mm from the target, and the board calibration residuals were 0.9 to 5.4 mm.
A square is 11 cm wide, so that is well inside it. The arm also reads its pose back and treats a miss over
1 cm as a failure.

## The vision

**Why markers instead of comparing pictures, as in the proposal?**
A marker says which piece is where and which way it is turned, and the robot needs that to pick up its own
pieces. It also means a hand over a square reads as covered, never as empty.

**Why do the X markers read only half the time?**
They are small (15 mm) and the camera runs at 1280 by 720. In synthetic tests no X marker was missed at
1080p, so a sharper camera or bigger markers is the fix. Meanwhile the game waits rather than guessing.

**What about different lighting?**
We did not test that systematically; all our measurements are from the lab table. It is a real limit.

**Why does the marker position need correcting?**
The marker is on top of the piece, above the table, and the camera looks at it from the side, so it appears
too far out. At 38 cm from the camera's axis, an X marker looks 3 cm off. We use the camera's position to
put it back.

## The arm

**Why did you drop MoveIt?**
Every move is a straight drop onto a spot or a carry at a fixed height, so there is nothing to plan around.
What we needed was to know, before moving, which wrist turn the arm can reach, so we worked that out in closed
form.

**How does the robot know which way to turn its wrist?**
The camera gives each piece's angle. An X can be gripped at four turns 90 degrees apart, so the code picks
the one the wrist can reach. The wrist's limit is about 149 degrees.

**What happens if a grasp fails?**
The gripper reading tells us if the fingers closed on nothing. It retries once; after that it moves clear and
asks the player to stand a piece up where the camera can see it, then continues when they press Resume.

**Why was the arm's own "success" reply not enough?**
It reported success even when the arm stopped short or did not move. So we read the pose back after every
move and treat more than 1 cm off as a failure.

**How long does a turn take?**
We did not time whole turns. The tool moves at about 14 cm/s plus 0.6 s to start, and the wrist turns at
about 14 degrees per second, so a 90 degree wrist turn takes about 7 seconds. That is why we turn the wrist as
little as we can.

## Safety

**How did you keep people safe around the arm?**
The arm moves slowly near the board, one of us always had a hand on the emergency stop, and the player only
reaches over the board when the arm is parked.

## The design

**Why a web app?**
Anyone can play from a browser, and its demo mode runs the same minimax with no hardware. It only draws the
game's state message, so it is not part of the arm's control.

**What was the fake arm for?**
It answers the same services as the real driver, with the speeds and gripper timing we measured. The game,
the camera code and the web app were built against it, so lab time went to grasping and calibration.

**Could this play other games, or a bigger board?**
The game is a nine-character string and the search is plain minimax, so another small game would be easy to
add. A bigger game would need a smarter search. The camera and arm parts would carry over.

**What would you change first?**
Log every trial from the start, then a sharper camera for the X markers, then one Linux machine for the
camera and ROS.

---

## Before you present

- Fill in your names.
- Check that the "Pending" targets on the page match what you say, or fill them in at `TARGETS` in
  `web/components/demonstration/results.tsx` if you have trial counts by then.
- Time a full read-through. If you run over, cut the third technical point in the method.
- Numbers to have in your head: 642 games (457 wins, 185 draws, 0 losses), 0.035 degrees, 2 to 17 mm,
  13 of 13 board markers in 20 of 20 frames, 8 of 8 pieces put back, 31.4 cm camera height.
