import os
import httpx
from dotenv import load_dotenv
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static

load_dotenv()

BASE_URL = os.getenv("FLAGSMITH_URL", "http://localhost:8000/api/v1")
TOKEN = os.getenv("FLAGSMITH_API_TOKEN")


class EditValueModal(ModalScreen[str | None]):
    """Modal dialog to edit a flag's Remote Config value."""

    CSS = """
    EditValueModal {
        align: center middle;
    }
    #dialog {
        width: 60;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label {
        margin-bottom: 1;
        text-style: bold;
    }
    #dialog Input {
        margin-bottom: 1;
    }
    #buttons {
        align: right middle;
        height: auto;
    }
    #buttons Button {
        margin-left: 1;
    }
    """

    def __init__(self, flag_name: str, current_value: str | None) -> None:
        super().__init__()
        self.flag_name = flag_name
        self.current_value = "" if current_value is None else str(current_value)

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(f"Edit Remote Config: {self.flag_name}")
            yield Input(
                value=self.current_value,
                placeholder="Enter string, number, or JSON (leave blank for null)",
                id="value_input",
            )
            with Horizontal(id="buttons"):
                yield Button("Cancel", variant="default", id="cancel")
                yield Button("Save", variant="primary", id="save")

    def on_mount(self) -> None:
        self.query_one("#value_input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            val = self.query_one("#value_input", Input).value
            self.dismiss(val)
        else:
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)


class FlagTUI(App):
    """Terminal Dashboard for Self-Hosted Flagsmith."""

    TITLE = "FlagTUI — Local Flagsmith Control Center"
    CSS = """
    #top-bar {
        height: 3;
        background: $panel;
        padding: 0 2;
        content-align: left middle;
        border-bottom: solid $primary;
    }
    #status-bar {
        height: 2;
        background: $surface;
        padding: 0 2;
        color: $text-muted;
        content-align: left middle;
    }
    DataTable {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("space", "toggle_flag", "Toggle ON/OFF", show=True),
        Binding("e", "edit_value", "Edit Config Value", show=True),
        Binding("tab", "switch_env", "Switch Env", show=True),
        Binding("r", "refresh_flags", "Refresh", show=True),
        Binding("q", "quit", "Quit", show=True),
    ]

    def __init__(self) -> None:
        super().__init__()
        if not TOKEN:
            raise RuntimeError("FLAGSMITH_API_TOKEN missing in .env file.")
        self.client = httpx.Client(
            base_url=BASE_URL,
            headers={
                "Authorization": f"Api-Key {TOKEN}",
                "Content-Type": "application/json",
            },
            timeout=10.0,
        )
        self.project: dict = {}
        self.environments: list[dict] = []
        self.env_index: int = 0
        self.flag_rows: list[dict] = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("Connecting to local Flagsmith...", id="top-bar")
        yield DataTable(cursor_type="row", id="flags_table")
        yield Static("Ready.", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#flags_table", DataTable)
        table.add_columns("Feature Flag", "Status", "Remote Config Value", "State ID")
        self.init_flagsmith()

    def set_status(self, msg: str) -> None:
        self.query_one("#status-bar", Static).update(msg)

    def init_flagsmith(self) -> None:
        try:
            projects = self.client.get("/projects/").json()
            self.project = projects[0]
            self.environments = self.client.get(
                f"/projects/{self.project['id']}/environments/"
            ).json()

            for idx, env in enumerate(self.environments):
                if env["name"].lower() == "development":
                    self.env_index = idx
                    break

            self.load_flags()
        except Exception as exc:
            self.set_status(f"[bold red]Connection Error:[/] {exc}")

    def current_env(self) -> dict:
        return self.environments[self.env_index]

    def load_flags(self) -> None:
        env = self.current_env()
        env_key = env["api_key"]

        env_pills = []
        for idx, e in enumerate(self.environments):
            if idx == self.env_index:
                env_pills.append(f"[bold reverse cyan] {e['name']} [/]")
            else:
                env_pills.append(f"[dim] {e['name']} [/]")

        banner = (
            f"[bold]Host:[/] {BASE_URL}   |   "
            f"[bold]Project:[/] {self.project['name']}   |   "
            f"[bold]Env:[/] {'  '.join(env_pills)}"
        )
        self.query_one("#top-bar", Static).update(banner)

        features_resp = self.client.get(
            f"/projects/{self.project['id']}/features/"
        ).json()
        features = features_resp.get("results", features_resp)
        name_map = {f["id"]: f["name"] for f in features}

        states_resp = self.client.get(f"/environments/{env_key}/featurestates/").json()
        states = states_resp.get("results", states_resp)

        table = self.query_one("#flags_table", DataTable)
        saved_row = table.cursor_row
        table.clear()
        self.flag_rows = []

        for s in states:
            fname = name_map.get(s["feature"], f"Feature #{s['feature']}")
            enabled = s["enabled"]
            val = s["feature_state_value"]

            status_badge = "[bold green]● ON[/]" if enabled else "[bold red]○ OFF[/]"
            display_val = f"[yellow]{val}[/]" if val not in (None, "") else "[dim]null[/]"

            self.flag_rows.append(
                {
                    "state_id": s["id"],
                    "feature_id": s["feature"],
                    "name": fname,
                    "enabled": enabled,
                    "value": val,
                }
            )
            table.add_row(f"[bold]{fname}[/]", status_badge, display_val, str(s["id"]))

        if self.flag_rows:
            table.move_cursor(row=min(saved_row, len(self.flag_rows) - 1))
        self.set_status(
            f"Loaded {len(self.flag_rows)} flags from '{env['name']}'. "
            "Use ↑/↓ to select, Space to toggle, E to edit config."
        )

    def get_selected_flag(self) -> dict | None:
        table = self.query_one("#flags_table", DataTable)
        if not self.flag_rows or table.cursor_row < 0:
            return None
        return self.flag_rows[table.cursor_row]

    def action_toggle_flag(self) -> None:
        flag = self.get_selected_flag()
        if not flag:
            return
        env = self.current_env()
        new_state = not flag["enabled"]
        try:
            resp = self.client.patch(
                f"/environments/{env['api_key']}/featurestates/{flag['state_id']}/",
                json={"enabled": new_state},
            )
            resp.raise_for_status()
            self.load_flags()
            state_txt = "ON" if new_state else "OFF"
            self.set_status(
                f"[bold green]Updated:[/] '{flag['name']}' is now [bold]{state_txt}[/] in {env['name']}."
            )
        except Exception as exc:
            self.set_status(f"[bold red]Toggle Failed:[/] {exc}")

    def action_edit_value(self) -> None:
        flag = self.get_selected_flag()
        if not flag:
            return

        def handle_save(new_val: str | None) -> None:
            if new_val is None:
                self.set_status("Edit cancelled.")
                return
            env = self.current_env()
            cleaned_val = None if new_val.strip() == "" else new_val
            try:
                resp = self.client.patch(
                    f"/environments/{env['api_key']}/featurestates/{flag['state_id']}/",
                    json={"feature_state_value": cleaned_val},
                )
                resp.raise_for_status()
                self.load_flags()
                self.set_status(
                    f"[bold green]Saved Config:[/] '{flag['name']}' value set to {cleaned_val!r}."
                )
            except Exception as exc:
                self.set_status(f"[bold red]Update Failed:[/] {exc}")

        self.push_screen(EditValueModal(flag["name"], flag["value"]), handle_save)

    def action_switch_env(self) -> None:
        if len(self.environments) > 1:
            self.env_index = (self.env_index + 1) % len(self.environments)
            self.load_flags()

    def action_refresh_flags(self) -> None:
        self.load_flags()


if __name__ == "__main__":
    FlagTUI().run()