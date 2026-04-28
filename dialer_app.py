import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from urllib import request, error


class DialerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Windows Desktop Dialer")
        self.root.geometry("520x360")
        self.root.resizable(False, False)

        self.connected = False
        self.monitoring = True
        self.prev_bytes = None

        self.connection_status = tk.StringVar(value="Disconnected")
        self.connection_code = tk.StringVar(value="Code: N/A")
        self.wifi_status = tk.StringVar(value="Wi-Fi: Unknown")
        self.speed_status = tk.StringVar(value="Net Speed: Unknown")
        self.offline_status = tk.StringVar(value="Offline: Yes")

        self._build_ui()
        self._start_monitor_thread()

    def _build_ui(self) -> None:
        title = ttk.Label(
            self.root,
            text="Desktop Dialer",
            font=("Segoe UI", 18, "bold"),
        )
        title.pack(pady=(18, 10))

        action_frame = ttk.Frame(self.root)
        action_frame.pack(pady=10)

        connect_btn = ttk.Button(action_frame, text="Connect", command=self.connect)
        connect_btn.grid(row=0, column=0, padx=8)

        disconnect_btn = ttk.Button(
            action_frame,
            text="Disconnect",
            command=self.disconnect,
        )
        disconnect_btn.grid(row=0, column=1, padx=8)

        status_frame = ttk.LabelFrame(self.root, text="Status")
        status_frame.pack(fill="both", expand=True, padx=18, pady=14)

        labels = [
            ("Connection", self.connection_status),
            ("Result", self.connection_code),
            ("Wi-Fi", self.wifi_status),
            ("Net Speed", self.speed_status),
            ("Offline", self.offline_status),
        ]

        for idx, (name, var) in enumerate(labels):
            key = ttk.Label(status_frame, text=f"{name}:", font=("Segoe UI", 10, "bold"))
            key.grid(row=idx, column=0, sticky="w", padx=12, pady=8)

            value = ttk.Label(status_frame, textvariable=var, font=("Segoe UI", 10))
            value.grid(row=idx, column=1, sticky="w", padx=8, pady=8)

        hint = ttk.Label(
            self.root,
            text="Connect checks internet reachability and reports success/failure code.",
            font=("Segoe UI", 9),
        )
        hint.pack(pady=(0, 12))

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def connect(self) -> None:
        self.connection_status.set("Connecting...")
        self.root.after(50, self._perform_connect)

    def _perform_connect(self) -> None:
        success, code = self._check_internet()
        if success:
            self.connected = True
            self.connection_status.set("Connected")
            self.connection_code.set(f"Successful code: {code}")
        else:
            self.connected = False
            self.connection_status.set("Connection Failed")
            self.connection_code.set(f"Unsuccessful code: {code}")
        self._refresh_status_once()

    def disconnect(self) -> None:
        self.connected = False
        self.connection_status.set("Disconnected")
        self.connection_code.set("Code: 0 (Manual Disconnect)")
        self.offline_status.set("Offline: Yes")

    def _check_internet(self) -> tuple[bool, str]:
        test_url = "https://clients3.google.com/generate_204"
        try:
            with request.urlopen(test_url, timeout=5) as response:
                return True, str(response.getcode())
        except error.HTTPError as http_err:
            return False, str(http_err.code)
        except Exception as err:  # noqa: BLE001
            return False, type(err).__name__

    def _get_wifi_status(self) -> str:
        if not sys.platform.startswith("win"):
            return "Wi-Fi: Unsupported (Windows only)"

        try:
            proc = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
            )
            output = proc.stdout.lower()
            if "state" in output and "connected" in output:
                return "Wi-Fi: Connected"
            if "state" in output and "disconnected" in output:
                return "Wi-Fi: Disconnected"
            return "Wi-Fi: Unknown"
        except Exception:  # noqa: BLE001
            return "Wi-Fi: Error"

    def _estimate_speed(self) -> str:
        try:
            import psutil  # type: ignore

            counters = psutil.net_io_counters()
            current_total = counters.bytes_sent + counters.bytes_recv
            if self.prev_bytes is None:
                self.prev_bytes = (time.time(), current_total)
                return "Net Speed: Measuring..."

            prev_time, prev_total = self.prev_bytes
            now = time.time()
            elapsed = max(now - prev_time, 0.1)
            speed_bps = (current_total - prev_total) / elapsed
            self.prev_bytes = (now, current_total)

            speed_mbps = (speed_bps * 8) / 1_000_000
            return f"Net Speed: {speed_mbps:.2f} Mbps"
        except Exception:
            return "Net Speed: Install psutil for live speed"

    def _refresh_status_once(self) -> None:
        wifi = self._get_wifi_status()
        self.wifi_status.set(wifi)

        speed = self._estimate_speed()
        self.speed_status.set(speed)

        is_offline = not self.connected
        self.offline_status.set(f"Offline: {'Yes' if is_offline else 'No'}")

    def _monitor_loop(self) -> None:
        while self.monitoring:
            self.root.after(0, self._refresh_status_once)
            time.sleep(2)

    def _start_monitor_thread(self) -> None:
        thread = threading.Thread(target=self._monitor_loop, daemon=True)
        thread.start()

    def on_close(self) -> None:
        self.monitoring = False
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    app = DialerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
