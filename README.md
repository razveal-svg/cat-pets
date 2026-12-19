<h1 align="center">Cat Pets</h1>

<p align="center">
  <strong>Lil Lil, Deejay, and D, living on top of whatever you are doing.</strong>
</p>

<p align="center">
  <img src="assets/3d/lil-sit.png" alt="Lil Lil sitting" width="220" />
  <img src="assets/3d/d-sit.png" alt="D sitting" width="220" />
  <img src="assets/3d/dj-sit.png" alt="Deejay sitting" width="220" />
</p>

---

## What is Cat Pets?

Cat Pets puts three real cats on a Windows desktop. Each one is a see-through window that stays above your other apps, while the keyboard stays with the program you are using.

They walk the screen, sit, nap, roll, chase the pointer, and play with each other. A pat brings up hearts and their name. A busy keyboard makes them perk up, and the letters you type stay in the app that already has focus.

## Meet them

| | Cat | On the desktop |
|---|---|---|
| <img src="assets/3d/lil-sit.png" alt="" width="96" /> | **Lil Lil** | Fluffy dark tortoiseshell, cream toes, yellow-amber eyes, purple collar. She takes her time. Short wanders, and she is the least likely to chase the pointer. |
| <img src="assets/3d/d-sit.png" alt="" width="96" /> | **D** | White longhair with a ginger cap, one ginger hip patch, and a green collar. He is the fastest, the most likely to start a game, and the one who breaks into a short sprint while you type. |
| <img src="assets/3d/dj-sit.png" alt="" width="96" /> | **Deejay** | Fluffy white, black cap, one black shoulder spot, pale green eyes, thick black tail. Middle pace, and the one most likely to follow the mouse. |

Higher on the screen they draw a little smaller, down to about 70% of full size, so a cat near the top of the monitor sits farther back than one standing on the taskbar.

## What you can do

| You | They |
|---|---|
| **Click** | Get a pat. Hearts, their name, and a wake-up if they were asleep. |
| **Double-click** | Tuck them in. They stay asleep until you click them. A busy keyboard leaves that nap alone. |
| **Drag** | Pick them up and set them down, including on another monitor. |
| **Right-click** a cat, or the tray icon | See who is out, open a cat who is missing, choose a costume, pause, or quit. |
| **Type** | Give them a little energy. Your keystrokes still go to the app you were typing in. |

Pause holds them still. Resume lets them carry on. Quit closes the whole group.

The costume menu has None, Halloween, and Christmas. Halloween adds a small wing on a cat who is sitting or walking. Christmas adds a hat, and bells for Lil Lil and D. Deejay's bell sits on the hat. The choice is remembered in `costume.txt` next to the program. That file stays on your computer.

A nap they start on their own ends by itself. A nap you start with a double-click waits for you.

## Two sizes

The same three cats come in two sizes. Both can be open at the same time.

**Big cats** walk anywhere on the screen, play with each other, and notice when you type. This is `cats.py`.

**Small cats** are about a third of that height. They walk the top edge of the windows you have open, and hop across when another window is close. When two meet on the same edge they can walk past each other, and sometimes they stop and play. Hold the pointer still just above a window and a red dot appears for one of them to chase. A window that already touches the top of the screen is left alone, because a cat this tall would sit off the screen. This is `small_cats.py`.

Click a small cat to pat them. Drag to pick one up. Double-click one cat, or choose **Sleep** from the right-click menu, to put them on the taskbar. They stay asleep until you click that cat or choose **Wake**. The same menu has **Close**. The big cats stay up.

## Getting started

Windows, with Python 3.

```powershell
git clone https://github.com/razveal-svg/cat-pets.git
cd cat-pets
py -m pip install pillow numpy scipy
pythonw cats.py
pythonw small_cats.py
```

`pythonw` starts them with no console window. The big cats use a tray icon labeled Cat Pets. The small cats use one labeled Small Cats.

On the computer this project was set up on, `Start Cat Pets.bat` and `Start Small Cats.bat` open the built programs in `dist`. On any other machine, use the `pythonw` commands above. Building those programs is covered under Project files.

## One cat, or all three

No arguments opens everyone.

```powershell
pythonw cats.py
pythonw cats.py "Lil Lil"
pythonw cats.py D
pythonw cats.py dj
```

Names they accept: `Lil Lil`, `lil`, `lillil`, `D`, `d`, `Deejay`, `deejay`, `dj`, and `all`.

If the pets are already running, starting again adds whoever you named and who is not out yet. They share one process, so they can still walk around each other and play. The tray menu lists each name with a tick when that cat is on screen. Choose a name there to bring a missing cat out.

## What they do on their own

They pick a spot on the monitor's work area and walk to it. The walk is two drawings, and each step keeps time with how fast they are moving, so the paws stay with the body.

When two cats are only trying to pass, they sidestep and keep their full bodies from sitting on top of each other. When one decides to play, they close in, square up, and trade a seated bop.

They also sit, flop onto a side, pounce, and follow the pointer for a few seconds before losing interest. After a while awake they may tuck themselves in for a short nap.

## Typing

A low-level keyboard hook counts key-down events and then passes each key along, so typing still lands in the app you are using. Shift, Ctrl, Alt, and the Windows keys are left out of the count. The count is the only thing kept.

That count becomes energy. Enough of it can wake a self-nap, or send D (and sometimes Deejay) on a short forward sprint. A nap you started yourself sleeps through it. Play, a chase, a roll, and a bop are left alone too.

`cats.log` is wiped at the start of a fresh run. After that it records that the windows opened, plus any error.

## Tech

- **Windows:** layered, always-on-top windows drawn with the Win32 API.
- **Python:** the app, the tray icon, and the keyboard hook.
- **Pillow, NumPy, and SciPy:** loaded when the pets start. Pillow draws the cats and the shadow under their feet.
- **Pictures:** transparent PNGs in `assets/3d`.

The windows refuse focus. Clicking a cat leaves the keyboard in the program you were already using.

## Project files

| Path | What it is |
|---|---|
| `cats.py` | The big pets. |
| `small_cats.py` | The small pets that walk on window tops. |
| `Start Cat Pets.bat` | Launches the big pets from `dist\Cat Pets.exe` on the original computer. |
| `Start Small Cats.bat` | Launches the small pets from `dist\Small Cats.exe` on the original computer. |
| `Cat Pets.spec` | Builds `dist\Cat Pets.exe`. |
| `Small Cats.spec` | Builds `dist\Small Cats.exe`. |
| `assets/3d/` | The sprites on screen: walk, sit, stand, and sleep for each cat. |
| `assets/costumes/` | Wing, hat, and bells drawn on the big pets. |
| `assets/cats.ico` | The icon used by the desktop shortcuts and the programs. |
| `assets/*.png` | Earlier photo cutouts. The running pets load the `3d` set. |
| `make_3d_sprites.py` | Turns green-screen renders into the transparent `3d` sprites. |
| `make_sprites.py` | The older photo-cutout pipeline. |
| `sample-reactions.png` | A saved sample of another reaction style. The pets leave it alone. |

A fresh clone already has the pictures the app needs. The two `make_` scripts look for source photos on the computer where the cats were drawn. Those photos stay on that computer.

To build the two programs yourself:

```powershell
py -m pip install pyinstaller
py -m PyInstaller --noconfirm "Cat Pets.spec"
py -m PyInstaller --noconfirm "Small Cats.spec"
```

Each command writes an exe into `dist`. That folder stays on your computer.

## License

This repository has no license file. The code and the cat pictures belong to [Raz](https://github.com/razveal-svg). Ask before you copy them.

---

<p align="center">
  Built by <a href="https://github.com/razveal-svg">Raz</a>
</p>
