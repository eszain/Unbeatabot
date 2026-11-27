"""Read the player's moves from the terminal and publish them on /player_move.

    ros2 run unbeatabot keyboard_input

Run it in its own terminal, because it reads stdin. It only checks that the input is a
square from 1 to 9. The game manager rejects taken squares and moves out of turn, and
says so in its own terminal.
"""
SQUARES = ('1', '2', '3', '4', '5', '6', '7', '8', '9')


def parse_square(text):
    """Return the square (1-9) that `text` names, or None if it is anything else."""
    text = text.strip()
    return int(text) if text in SQUARES else None


def read_moves(send, ask=input):
    """Prompt for squares and pass each valid one to send(square), until ask() raises."""
    while True:
        text = ask('Your square (1-9): ')
        square = parse_square(text)
        if square is None:
            print(f'{text!r} is not a square. Enter one number from 1 to 9.')
        else:
            send(square)


def main(args=None):
    # ROS is imported here so the functions above can be tested without it.
    import rclpy
    from std_msgs.msg import Int8

    rclpy.init(args=args)
    node = rclpy.create_node('keyboard_input')
    publisher = node.create_publisher(Int8, 'player_move', 10)

    def send(square):
        if publisher.get_subscription_count() == 0:
            print('Nothing is listening on /player_move, so the move was not sent. '
                  'Start the game manager and enter the square again.')
            return
        publisher.publish(Int8(data=square))
        print(f'Sent square {square}.')

    try:
        read_moves(send)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
