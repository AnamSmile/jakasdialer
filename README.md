# Windows Desktop Dialer

Simple Python/Tkinter desktop dialer UI with:

- Connect and Disconnect buttons
- Connection status + success/failure code
- Wi-Fi status
- Net speed status
- Offline status

## Run

```bash
python dialer_app.py
```

## Notes

- The app is designed for Windows (Wi-Fi status uses `netsh wlan show interfaces`).
- On non-Windows systems, Wi-Fi status is shown as unsupported.
- Install `psutil` for live net speed readings:

```bash
pip install psutil
```
