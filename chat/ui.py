import threading
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from .node import Event, Node


class ChatUI:
    def __init__(self, node: Node):
        self.node = node
        self.lines: list[str] = []
        self._lock = threading.Lock()
        self.live = Live(self._render(), refresh_per_second=4, screen=False)

    def run(self):
        with self.live:
            try:
                while True:
                    text = input("> ")
                    if text.strip() == "/quit":
                        break
                    if text.strip():
                        self.node.broadcast_chat(text)
            except (KeyboardInterrupt, EOFError):
                pass

    def add_event(self, event: Event):
        line = self._format_event(event)
        with self._lock:
            self.lines.append(line)
            if len(self.lines) > 50:
                self.lines = self.lines[-50:]
        self.live.update(self._render())

    def _format_event(self, event: Event) -> str:
        ts = event.timestamp.strftime("%H:%M:%S")
        if event.kind == "chat_in":
            return f"[cyan][{ts}] <{event.peer_name} ({event.peer_ip})> {event.text}[/cyan]"
        elif event.kind == "chat_out":
            return f"[green][{ts}] [you] {event.text}[/green]"
        elif event.kind == "peer_connected":
            return f"[yellow][{ts}] *** {event.peer_name} ({event.peer_ip}) joined[/yellow]"
        elif event.kind == "peer_disconnected":
            return f"[red][{ts}] *** {event.peer_name} ({event.peer_ip}) left[/red]"
        elif event.kind == "history":
            return f"[dim][{ts}] (history) <{event.peer_name} ({event.peer_ip})> {event.text}[/dim]"
        return f"[{ts}] {event.text}"

    def _render(self) -> Layout:
        with self._lock:
            lines_copy = list(self.lines[-30:])
        content = Text.from_markup("\n".join(lines_copy) if lines_copy else "[dim]No messages yet[/dim]")
        layout = Layout()
        layout.update(Panel(content, title="P2P Chat", border_style="blue"))
        return layout
