# Pocket Deck Studio
One Android phone app controls a Windows or macOS laptop. The phone runs a bundled interface in its own full-screen portrait activity. Once installed, open its icon in the Android app drawer or add the icon to Home.

## Try the packaged preview
Download [PocketDeck.apk](builds/PocketDeck.apk) and [its matching companion](builds/PocketDeck-Companion.zip). Extract the companion and run Start.cmd on Windows or Start.command on Mac with Python 3. Enter the displayed Wi-Fi address and code in the phone app. This preview uses manual pairing and has not been tested on a physical phone.

The Android Studio source below is a separate development build with automatic discovery. Use it with the companion directory in this repository. The Gmail buttons default to Google account indexes 0 and 1. To select specific inboxes, set the environment variables POCKETDECK_MAIL_1 and POCKETDECK_MAIL_2 to your email addresses on the laptop before launching either companion. Keep these values local.

## Build and install the Android app
For an automatic local build, extract the entire project and run `py -3.12 build_android.py` on Windows or `python3 build_android.py` on Mac from this folder. Requires Python 3.12+ and internet access. The installer downloads JDK 17, Gradle 8.9, Android command-line tools, Platform 35, Build Tools 34.0.0 and platform-tools to ~/.pocketdeck-build. Review the SDK licenses when prompted. The finished file is app/build/outputs/apk/debug/app-debug.apk. The installer can reuse its tools on subsequent builds.

This package contains source. Open the PocketDeck-Studio directory in Android Studio with JDK 17, Android SDK 35 and Gradle 8.9 (choose a local Gradle installation if Studio requests a distribution). Run the app on the connected Samsung with USB debugging enabled, or use Build APK(s) and install app/build/outputs/apk/debug/app-debug.apk. USB is only needed if installing through Studio. Devices must run Android 8 or later.
Alternatively put the contents of this directory at the root of your own GitHub repository, including .github/workflows/build.yml. Run the Android APK workflow and download its APK artifact. Debug signing keys from separate builds may differ. If an update reports a signature mismatch, uninstall the earlier debug build and pair again.

## Laptop
Install Python 3. On Windows double-click companion/Start.cmd. On Mac open companion/Start.command, or run python3 deck.py from that directory. Allow incoming connections on the private network. On Mac allow Terminal Accessibility and Automation permissions for presentation and browser controls when prompted. Keep the companion running and the laptop unlocked.

## Pair
Use a trusted private Wi-Fi network. The companion uses local HTTP with a bearer token; discovery uses UDP broadcast. Both use port 8765. On the phone select your discovered laptop and enter its six-digit code. The app remembers the last laptop on this installation. Use Laptop to switch or re-pair after an IP change. If broadcast is blocked, manually enter the companion's displayed address inside the app. Guest networks with device isolation prevent control.

## Controls
Slide opens Chrome, Edge, Finder/File Explorer, a new tab or either configured Gmail inbox. Select a browser to target New tab and Gmail. Google handles sign-in on the laptop.
Present opens Microsoft PowerPoint. With the desired presentation in front, start the show and use previous, next, blackout or end. Media sends system playback shortcuts. Volume is accessible on every deck page: tap minus/plus, drag the dial vertically, or tap the dial to mute. The strip confirms command delivery. It does not display measured system volume. Desktop offers system shortcuts appropriate to the connected OS.

To revoke all phones stop the companion and remove pairing.key inside %LOCALAPPDATA%\PocketDeck on Windows or ~/Library/Application Support/PocketDeck on macOS. Companion and browser versions of Pocket Deck use the same port; stop an older launcher before starting this one.
