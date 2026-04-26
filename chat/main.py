import argparse

from .node import Node
from .ui import ChatUI


def main():
    parser = argparse.ArgumentParser(description="P2P LAN Chat")
    parser.add_argument("--ip", required=True, help="IP")
    parser.add_argument("--name", required=True, help="Name")
    args = parser.parse_args()

    ui = ChatUI.__new__(ChatUI)
    node = Node(args.ip, args.name, lambda event: ui.add_event(event))
    ChatUI.__init__(ui, node)

    node.start()
    ui.run()


if __name__ == "__main__":
    main()
