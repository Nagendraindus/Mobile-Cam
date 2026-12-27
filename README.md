# PhoneCam

Use your Android phone as a webcam for your Windows PC over Wi-Fi.

## Features

**Camera and connection**
- Appears as **PhoneCam** in Zoom, Meet, Teams and similar apps
- Finds your phone automatically and remembers the PIN
- Front or back camera, zoom, flash and tap to focus

**Picture**
- Mirror and rotate
- Auto-enhance, brightness, contrast, saturation, warmth and sharpness
- Show or hide the preview

**Capture**
- **Snapshot:** saves the current video frame
- **Camera:** takes a photo with the phone
- Photos are saved to `Pictures\PhoneCam`

## Requirements

- Android 7.0 or later
- 64-bit Windows
- Phone and PC on the same Wi-Fi network

## Install

Download from this repository’s **Releases** page:

1. On the phone, install the `.apk` file. Allow installs from unknown apps if asked.
2. On the PC, run `PhoneCamSetup.exe`.

## Use

1. Open PhoneCam on the phone and keep it on screen.
2. Open PhoneCam on the PC. It searches for the phone (or type the IP).
3. Enter the PIN shown on the phone and click **Start webcam**.
4. In your call app, choose the **PhoneCam** camera.

For a wide picture, turn on auto-rotate and hold the phone sideways.

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone not found | Use the same Wi-Fi (not a guest network), allow PhoneCam through Windows Firewall, or type the IP |
| Wrong PIN | Enter the PIN currently shown on the phone |
| Camera not listed | Restart the call app |
| Files in use while uninstalling | Close Chrome and call apps, then restart the PC if asked |

## Privacy and limitations

- Video is **not encrypted**, so use trusted networks only
- The PC stores the PIN as plain text
- No microphone audio or video recording
- The installer is not code-signed, so Windows may show a warning

## Project layout

| Path | Contents |
|---|---|
| `app/` | Android app (Kotlin, CameraX) |
| `desktop/` | Windows app (Python) |
| `installer/` | Inno Setup script |
| `.github/workflows/` | Cloud builds |

## Credits

The virtual camera uses the driver from [Unity Capture](https://github.com/schellingb/UnityCapture), under its own license terms.
