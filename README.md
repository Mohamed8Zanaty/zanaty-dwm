<div align="center">

# Zanaty DWM · Emerald Edition

A keyboard-driven X11 desktop for Void Linux, with a clickable status bar and English and Arabic keyboard layouts.

![Void Linux](https://img.shields.io/badge/Void_Linux-101917?style=flat-square&logo=voidlinux&logoColor=00DFA2)
![dwm 6.8](https://img.shields.io/badge/dwm-6.8-00DFA2?style=flat-square&labelColor=101917)
![Session X11](https://img.shields.io/badge/session-X11-90BBAF?style=flat-square&labelColor=101917)
![runit](https://img.shields.io/badge/init-runit-90BBAF?style=flat-square&labelColor=101917)

[Install](#installation) · [Shortcuts](#shortcuts) · [Customize](#customization) · [Recovery](#recovery)

<img src="docs/emerald/Emerald-Z.png" width="760" alt="Emerald wallpaper featuring a circuit-board Z on a dark green background">

</div>

## The desktop

Press **Super + Enter** to launch Alacritty. Open an application with **Super + D**, send its window to another tag with **Super + Shift + 2**, then switch to it with **Super + 2**. The scratchpad gives you a terminal on demand without rearranging the tiled windows.

- **Window management** — smart gaps, tag previews, a floating scratchpad and an Alt + Tab switcher.
- **Status bar** — click the network, Bluetooth, battery, notifications or music controls to open the corresponding menu.
- **Daily tools** — Rofi launchers, CopyQ history, Flameshot screenshots and a wallpaper picker.
- **Laptop controls** — volume and brightness overlays, power profiles and touchpad gestures.

### Theme previews

<table>
<tr>
<td width="63%" align="center"><img src="docs/emerald/emerald-sddm-preview.png" alt="Preview of the optional Emerald SDDM login theme"></td>
<td width="37%" align="center"><img src="docs/emerald/emerald-osd-preview.png" alt="Volume, brightness and muted microphone overlays"></td>
</tr>
<tr><td align="center">Optional SDDM theme</td><td align="center">Media overlays</td></tr>
</table>

The login screen is a theme preview. The desktop installer adds the X11 session entry when missing and leaves the active SDDM theme unchanged.

## Installation

### Quick install · v1.0.0

For a fresh installation on Void Linux, review [the installer](emerald-install.py) first. Run the following command as your desktop user with Git, Python 3 and sudo available.

```bash
git clone --branch v1.0.0 --single-branch https://github.com/Mohamed8Zanaty/zanaty-dwm.git "$HOME/Projects/zanaty-dwm" && python3 "$HOME/Projects/zanaty-dwm/emerald-install.py" --install
```

This checks out the **v1.0.0** tag in detached HEAD mode. If the destination already contains files, cloning stops before the installer runs. Keep the checkout in place after installation. To review dependencies first, use the steps below.

### Step-by-step installation

Designed for **Void Linux with Xorg and runit**. The original machine is a Dell G3 3590 with Intel graphics and a GeForce GTX 1650. Keep another working desktop session available during setup.

1. Start with Git, Python 3, XBPS, sudo, D-Bus, elogind and an X11-capable display manager. Install **JetBrainsMono Nerd Font** for the tag icons. Check that D-Bus and your display manager are running.
2. Clone the release into the session directory.

```bash
git clone --branch v1.0.0 --single-branch https://github.com/Mohamed8Zanaty/zanaty-dwm.git "$HOME/Projects/zanaty-dwm"
```

Keep the checkout at this exact location. If the directory already contains your own setup, back it up and review it before installing. The session runs the scripts and executable directly from this checkout.

3. Review [the installer](emerald-install.py) and run the checks.

```bash
cd "$HOME/Projects/zanaty-dwm" && python3 emerald-install.py --check
```

4. Review missing dependencies. The installer offers available packages through XBPS, builds dwm in a temporary directory and shows the proposed file changes. It calls sudo for package installation and a missing session entry.

```bash
cd "$HOME/Projects/zanaty-dwm" && python3 emerald-install.py --install
```

5. Save your work, log out and choose **Zanaty Emerald (dwm)** in the session picker. Verify the terminal, network, sound and screen lock before relying on the new session.

The installer leaves service activation, bootloader settings, Plymouth, graphics drivers and browser profiles to the user. Optional programs such as Firefox, Dolphin and VSCodium need to be installed separately.

## Shortcuts

**Super** is usually the Windows key. Press **Super + F1** to search the configured shortcuts. See [config.h](dwm/config.h) for the complete bindings.

| Keys | Action |
| --- | --- |
| Super + Enter | Launch Alacritty |
| Super + D / Super + R | Browse applications / run a command |
| Super + A | Quick settings |
| Super + S | Toggle the scratchpad |
| Super + E / W / V | Dolphin / Firefox / VSCodium |
| Super + Shift + V | Clipboard history |
| Super + N / Super + Shift + B | Network / Bluetooth |
| Super + Shift + N | Notification center |
| Super + P | Display settings |
| Super + Shift + W | Wallpaper picker |
| Print / Super + Shift + S | Select a screenshot region |
| Super + Shift + L | Lock the session |
| Super + X | Power menu |
| Alt + Shift | Switch between US and Egyptian Arabic layouts |

### Windows and tags

| Keys | Action |
| --- | --- |
| Super + 1–9 | View a tag |
| Super + Shift + 1–9 | Move the focused window to a tag |
| Super + Tab | Return to the previous tag selection |
| Alt + Tab | Open the window switcher |
| Super + J / K | Focus the next / previous window |
| Super + H / L | Shrink / expand the master area |
| Super + Shift + Enter | Promote a tiled window to master |
| Super + Shift + Space | Toggle floating |
| Super + B | Toggle the status bar |
| Super + Q | Close the focused window |
| Super + Shift + Q | End the dwm session |

## Customization

| File | What to adjust |
| --- | --- |
| [dwm/config.h](dwm/config.h) | Keys, fonts, colors, rules and tags |
| [scripts/start-dwm.sh](scripts/start-dwm.sh) | Session startup, keyboard layouts and touchpad |
| [scripts/emerald-bar.py](scripts/emerald-bar.py) | Status blocks and click actions |
| [config/rofi/emerald.rasi](config/rofi/emerald.rasi) | Menu layout and colors |
| [config/alacritty/alacritty.toml](config/alacritty/alacritty.toml) | Terminal appearance |
| [config/picom/picom.conf](config/picom/picom.conf) | Compositing, opacity and transitions |

After editing dwm source or headers, rerun the installer to rebuild. Log back in to load the new binary.

### Laptop checklist

- Check your touchpad name with `xinput list`. The startup script and gesture support may reference a Dell-specific device.
- Compare `ls /sys/class/backlight` and `ls /sys/class/power_supply` with the names used by the media and battery scripts.
- Test `wpctl status` and `powerprofilesctl list` before enabling automatic profile switching.
- Test the manual lock first. Lid locking and system suspend are separate behaviors. Verify both on your hardware before transporting a closed laptop.

## Recovery

From another working session, restore the files saved by the most recent installer snapshot.

```bash
cd "$HOME/Projects/zanaty-dwm" && python3 emerald-install.py --restore
```

The installer checks for changes before restoring files. Installed packages remain on the system. Keep your own backup of personal configuration and any edits outside the installer.

## Credits

Built on [dwm](https://dwm.suckless.org/) by the suckless community. The original [dwm license and copyright notices](dwm/LICENSE) are preserved. See each bundled component for its applicable terms.
