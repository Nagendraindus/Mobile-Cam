# PhoneCam

Use your Android phone as a webcam for your Windows PC over Wi-Fi.

## Features

- Live video from the front or back camera
- Appears as **PhoneCam** in Zoom, Meet, Teams and similar apps
- Desktop app with live preview, which remembers the phone’s IP
- 6-digit PIN, newly generated when the app starts

## Requirements

- Android 7.0 or later
- 64-bit Windows
- Phone and PC on the same Wi-Fi network

## Install

Download the builds from the **Actions** tab (sign in to GitHub):

1. `PhoneCam-apk`: unzip and install `app-debug.apk` on the phone.
2. `PhoneCam-setup`: unzip and run `PhoneCamSetup.exe` on the PC.

## Use

1. Open PhoneCam on the phone and keep it on screen.
2. Open PhoneCam on the PC, enter the IP and PIN shown on the phone, then click **Start webcam**.
3. In your call app, choose the **PhoneCam** camera.

You can also view it in a browser at `http://<phone-ip>:8080`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Cannot connect | Check both devices are on the same Wi-Fi, not a guest network |
| Wrong PIN | Enter the PIN currently shown on the phone |
| Camera not listed | Restart the call app |
| New APK will not install | Uninstall the old app first |

## Limitations

- No microphone audio
- Video is **not encrypted**, so use trusted networks only
- The installer is not code-signed, so Windows may show a warning

## Project layout

| Path | Contents |
|---|---|
| `app/` | Android app (Kotlin, CameraX) |
| `desktop/` | Windows app (Python) |
| `installer/` | Inno Setup script |
| `.github/workflows/` | Cloud builds |

## Credits

The virtual camera uses the driver from [Unity Capture](https://github.com/schellingb/UnityCapture) by its authors, under its own license terms.
