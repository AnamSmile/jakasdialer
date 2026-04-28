import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from urllib import error, request


class DialerApp:
    REFRESH_MS = 2000

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Windows Desktop Dialer")
        self.root.geometry("560x390")
        self.root.resizable(False, False)

        self.connected = False
        self.busy = False
        self.prev_bytes: tuple[float, int] | None = None

        self.connection_status = tk.StringVar(value="Disconnected")
        self.connection_code = tk.StringVar(value="Code: N/A")
        self.wifi_status = tk.StringVar(value="Unknown")
        self.speed_status = tk.StringVar(value="Measuring...")
        self.offline_status = tk.StringVar(value="Yes")
        self.username = tk.StringVar()
        self.password = tk.StringVar()

        self.connect_btn: ttk.Button
        self.disconnect_btn: ttk.Button

        self._build_ui()
        self._schedule_status_refresh()

    def _build_ui(self) -> None:
        title = ttk.Label(self.root, text="Desktop Dialer", font=("Segoe UI", 18, "bold"))
        title.pack(pady=(18, 8))

        subtitle = ttk.Label(
            self.root,
            text="Connect checks reachability and returns successful/unsuccessful code.",
            font=("Segoe UI", 9),
        )
        subtitle.pack(pady=(0, 10))

        actions = ttk.Frame(self.root)
        actions.pack(pady=(0, 12))

        creds = ttk.LabelFrame(self.root, text="Credentials")
        creds.pack(fill="x", padx=18, pady=(0, 10))

        username_label = ttk.Label(creds, text="Username:")
        username_label.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))
        username_entry = ttk.Entry(creds, textvariable=self.username, width=34)
        username_entry.grid(row=0, column=1, sticky="w", padx=8, pady=(10, 6))

        password_label = ttk.Label(creds, text="Password:")
        password_label.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))
        password_entry = ttk.Entry(creds, textvariable=self.password, show="*", width=34)
        password_entry.grid(row=1, column=1, sticky="w", padx=8, pady=(0, 10))

        self.connect_btn = ttk.Button(actions, text="Connect", command=self.connect)
        self.connect_btn.grid(row=0, column=0, padx=8)

        self.disconnect_btn = ttk.Button(actions, text="Disconnect", command=self.disconnect)
        self.disconnect_btn.grid(row=0, column=1, padx=8)

        status_frame = ttk.LabelFrame(self.root, text="Status")
        status_frame.pack(fill="both", expand=True, padx=18, pady=8)

        rows = [
            ("Connection", self.connection_status),
            ("Result", self.connection_code),
            ("Wi-Fi", self.wifi_status),
            ("Net Speed", self.speed_status),
            ("Offline", self.offline_status),
        ]

        for idx, (label_text, var) in enumerate(rows):
            key = ttk.Label(status_frame, text=f"{label_text}:", font=("Segoe UI", 10, "bold"))
            key.grid(row=idx, column=0, sticky="w", padx=12, pady=8)

            value = ttk.Label(status_frame, textvariable=var, font=("Segoe UI", 10))
            value.grid(row=idx, column=1, sticky="w", padx=8, pady=8)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def connect(self) -> None:
        if self.busy:
            return

        if not self.username.get().strip() or not self.password.get():
            self.connected = False
            self.connection_status.set("Connection Failed")
            self.connection_code.set("Unsuccessful code: AUTH_MISSING")
            self.offline_status.set("Yes")
            self._set_buttons_state()
            return

        self.busy = True
        self.connection_status.set("Connecting...")
        self.connection_code.set("Code: pending")
        self._set_buttons_state()

        worker = threading.Thread(target=self._connect_worker, daemon=True)
        worker.start()

    def _connect_worker(self) -> None:
        success, code = self._check_internet()
        self.root.after(0, self._finish_connect, success, code)

    def _finish_connect(self, success: bool, code: str) -> None:
        self.busy = False
        self.connected = success

        if success:
            self.connection_status.set("Connected")
            self.connection_code.set(f"Successful code: {code}")
        else:
            self.connection_status.set("Connection Failed")
            self.connection_code.set(f"Unsuccessful code: {code}")

        self._set_buttons_state()
        self._refresh_status_once()

    def disconnect(self) -> None:
        if self.busy:
            return

        self.connected = False
        self.connection_status.set("Disconnected")
        self.connection_code.set("Code: 0 (Manual Disconnect)")
        self.offline_status.set("Yes")
        self._set_buttons_state()

    def _set_buttons_state(self) -> None:
        if self.busy:
            self.connect_btn.configure(state="disabled")
            self.disconnect_btn.configure(state="disabled")
            return

        self.connect_btn.configure(state="normal" if not self.connected else "disabled")
        self.disconnect_btn.configure(state="normal" if self.connected else "disabled")

    def _check_internet(self) -> tuple[bool, str]:
        test_url = "https://clients3.google.com/generate_204"
        try:
            with request.urlopen(test_url, timeout=5) as response:
                return response.status == 204, str(response.status)
        except error.HTTPError as http_err:
            return False, str(http_err.code)
        except Exception as err:  # noqa: BLE001
            return False, type(err).__name__

    def _get_wifi_status(self) -> str:
        if not sys.platform.startswith("win"):
            return "Unsupported (Windows only)"

        try:
            proc = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
            )
            output = proc.stdout.lower()

            if "state" in output and "disconnected" in output:
                return "Disconnected"
            if "state" in output and "connected" in output:
                return "Connected"
            return "Unknown"
        except Exception:  # noqa: BLE001
            return "Error"

    def _estimate_speed(self) -> str:
        try:
            import psutil  # type: ignore

            counters = psutil.net_io_counters()
            current_total = counters.bytes_sent + counters.bytes_recv

            if self.prev_bytes is None:
                self.prev_bytes = (time.time(), current_total)
                return "Measuring..."

            prev_time, prev_total = self.prev_bytes
            now = time.time()
            elapsed = max(now - prev_time, 0.1)
            bytes_per_sec = max((current_total - prev_total) / elapsed, 0.0)
            self.prev_bytes = (now, current_total)

            mbps = (bytes_per_sec * 8) / 1_000_000
            return f"{mbps:.2f} Mbps"
        except Exception:
            return "Install psutil for live speed"

    def _refresh_status_once(self) -> None:
        self.wifi_status.set(self._get_wifi_status())
        self.speed_status.set(self._estimate_speed())

        online, _ = self._check_internet()
        self.offline_status.set("No" if online else "Yes")

    def _schedule_status_refresh(self) -> None:
        self._refresh_status_once()
        self.root.after(self.REFRESH_MS, self._schedule_status_refresh)

    def on_close(self) -> None:
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    DialerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
