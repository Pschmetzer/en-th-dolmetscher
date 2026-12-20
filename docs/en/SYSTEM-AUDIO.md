# Recording system audio (for example a video call with your partner)

With the **System audio** source the app listens to what the Mac plays, such as the partner's voice in a video call, instead of the microphone. macOS only allows this through a virtual loopback device. The app does not set it up and installs nothing.

## Set up

1. **Install a loopback device**, for example BlackHole (2 channels). Similar devices are recognised too: Loopback Audio, Soundflower, iShowU, Background Music, VB-Cable.
2. In **Audio MIDI Setup** create a **Multi-Output Device** (plus sign, bottom left) and tick your speakers (or headphones) and the loopback device. This way you still hear the call yourself.
3. In the call app (or in System Settings under Sound) choose the **Multi-Output Device as output**.
4. In the Dolmetscher app settings (tab "Experimental") set the **recording source** to *System audio (loopback device)*. With *Microphone* the app records only you again.
5. Leave the **app's output device** (Settings, output) on speakers or headphones, **not** on the loopback or Multi-Output device.

## Echo protection

If the app's playback goes to the loopback device, the recording hears itself and the translation is translated again. So the engine checks the chosen output devices (general, "my language", "partner's language") when it starts in system audio mode. If one of them is a loopback device, it reports `system_audio_echo` and asks you to pick another output. It does not reroute anything. If no output device is chosen, the system default applies and is not checked: if the Multi-Output Device is the system output but the app output is on "Default", pick speakers or headphones for the app explicitly.

## Check

- `python3 avhelper.py prep` shows whether a loopback device was found (`ready`) and names it.
- `python3 dolmetscher.py --source system` starts the engine with this source (protocol: [PROTOKOLL.md](../PROTOKOLL.md), `--source`).
- Without a device the app says "No loopback device found"; the microphone source still works.

German: [../SYSTEMAUDIO.md](../SYSTEMAUDIO.md)
