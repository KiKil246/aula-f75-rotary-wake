# AULA F75 rotary wake

Wake a sleeping wireless AULA F75 by turning the volume knob. One owner confirmed that the patched keyboard wakes when turned in either direction. This patch targets a specific 60 KiB firmware build for the original tri-mode F75.

## Build and install on Windows

You need Python 3.8 or later and [sinowisp v2.1.0](https://github.com/karstx/sinowisp/releases/tag/v2.1.0). Connect the F75 by USB, move its switch to the middle position and open PowerShell in the folder containing `patch.py` and `sinowisp.exe`.

1. Save your current application firmware. Choose a fresh backup filename and keep it for recovery. The sinowisp documentation describes how reading can set the application-enable byte. [Upstream read and write notes](https://github.com/karstx/sinowisp#usage)

   ```powershell
   .\sinowisp.exe read -d aula-f75 F75-backup.hex
   ```

2. Generate the patched image. The script verifies the Intel HEX records and checks the firmware fingerprint. An unknown build stops here. The output differs from the supported input in 12 bytes.

   ```powershell
   py -3 patch.py F75-backup.hex F75-rotary-wake.hex
   ```

3. Flash the new image and keep the cable connected until the write completes. An interrupted or incompatible flash can leave the keyboard unresponsive.

   ```powershell
   .\sinowisp.exe write -d aula-f75 F75-rotary-wake.hex
   ```

4. Switch to 2.4 GHz, let the keyboard sleep and turn the knob without pressing it. To restore the original firmware while the keyboard is still accessible over USB, use:

   ```powershell
   .\sinowisp.exe write -d aula-f75 F75-backup.hex
   ```

## How it works

The stock firmware reads the two encoder signals on P0.5 and P0.6 to determine the direction of rotation. The patch keeps P0.5 configured as an input with its pull-up enabled during sleep. Turning in either direction changes that signal. Both sleep paths enable the existing INT2 handler on either edge, and the wake routine disables it again. Normal volume handling resumes after wake-up.

The build check allows differences at the 15 addresses that differed between the factory image and the owner's original backup. The script preserves those bytes. Compatibility with other F75 revisions, Bluetooth wake and the effect on battery life have not been measured.
