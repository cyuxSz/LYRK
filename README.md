<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png" />
  <img src="docs/assets/banner.png" alt="LYRK, spelled with four story cards joined by a cable" width="960" />
</picture>

# LYRK

**A desktop canvas to plan the characters, dialogue and choices of your game, and send them to Unity.**

Write your story as cards. Join them with cables. Unity reads the same file and keeps it up to date.

![Status: in development](https://img.shields.io/badge/status-in%20development-ffd58a?style=flat-square&labelColor=171a36)
![Platform: Windows](https://img.shields.io/badge/platform-Windows-7fa8ff?style=flat-square&labelColor=171a36)
[![Written in Blood 0.0.20](https://img.shields.io/badge/written%20in-Blood%200.0.20-f08bb0?style=flat-square&labelColor=171a36)](https://github.com/anomalyco/blood)
![Unity 6000.3](https://img.shields.io/badge/Unity-6000.3-b592f5?style=flat-square&labelColor=171a36)

<sub>**English** · [Español](docs/readme/README_es.md)</sub>

<p>
  <a href="#what-it-does-today">What it does</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#preview">Preview</a> ·
  <a href="#try-it">Try it</a> ·
  <a href="#in-development">In development</a>
</p>

</div>

---

## Why LYRK

<img src="docs/assets/logo.png" alt="LYRK logo: a window shaped like an L with a sunset inside" width="130" align="right" />

A game story starts in notes, and then someone copies it into the engine by hand. Every change has to be copied again.

With LYRK you draw the story once. The canvas is saved as a readable JSON file, and a Unity package turns it into dialogue, choices and animations.

## What it does today

- **Cards.** Notes, characters, dialogue and choices, with colors, duplicate, undo and redo.
- **Cables.** Drag from the blue dot of a card to create the next one.
- **Autosave.** Your canvas is a readable JSON file, with a spare copy in case it gets damaged.
- **Pixel-art characters.** Create sprite sheets with Antigravity, using your own session and quota. LYRK never reads or stores that session.
- **Unity package.** Each canvas becomes an asset with its dialogue, its choices and its animations already cut.

The app is in Spanish. Its window, folders and Unity menu still say "Taller", its earlier name.

## How it works

```mermaid
flowchart LR
  A["LYRK canvas"] --> B["lienzo.json + sprites"]
  B --> C["Unity package"]
  C --> D["Your game"]
  A --> E["Antigravity"]
  E --> F["Clean-up: background, pixels, palette"]
  F --> B
```

LYRK only passes data along. It never writes inside your Unity project and never runs your game.

| Folder | What is inside |
|---|---|
| `app/` | The window, the data model and saving |
| `personajes/` | Creates the sprite sheet and cleans it into pixel art |
| `unity/com.taller.lienzo/` | The Unity package, with its [guide](unity/com.taller.lienzo/README.md) in Spanish |
| `parches/` | Changes that Blood 0.0.20 needs on Windows |

## Preview

<div align="center">
  <img src="docs/assets/ui-preview.png" alt="LYRK canvas with a character, dialogue, a choice, notes and a 3D model" width="960" />
  <br />
  <sub>Real capture of the version in development, with a sample story. The code in <code>main</code> has fewer features.</sub>
</div>

## Try it

There is no installer yet, so you build it yourself on Windows. You need:

- [Blood 0.0.20](https://github.com/anomalyco/blood/releases/tag/v0.0.20) together with its source code
- LLVM
- Python with Pillow and NumPy
- Git Bash

```sh
git clone https://github.com/cyuxSz/LYRK && cd LYRK
export BLOOD_DIR=/path/to/blood
git -C "$BLOOD_DIR" apply "$PWD/parches/blood-0.0.20-windows.patch"   # only once
./construir.sh probar     # run the tests
./construir.sh compilar   # create lyrk.exe
```

| Key | What it does |
|---|---|
| `N` | New card |
| `Enter` / `Delete` | Edit or delete the selected card |
| `Ctrl+D` | Duplicate |
| `Ctrl+Z` / `Ctrl+Y` | Undo and redo |
| `Ctrl+0` | Fit the whole canvas on screen |

## In development

These features are written and under review in the [open pull requests](https://github.com/cyuxSz/LYRK/pulls). They are not in `main` yet.

- Three themes: constellation, solar garden and outline
- Play through the story inside the app, and find broken paths
- Variables and conditions, such as "only if you have the key"
- Version history, and variants to try another direction
- Moving sprites, 3D models and documents inside the cards
- Search across the whole canvas

<div align="center">
  <img src="docs/assets/ui-play.png" alt="Playing through the story inside LYRK" width="470" />
  <img src="docs/assets/ui-garden.png" alt="The solar garden theme" width="470" />
  <br />
  <sub>Playing through the story, and the solar garden theme. Real captures of the version in development.</sub>
</div>

To try that version, use Git Bash on Windows with Git, `curl`, Clang (LLVM), the Visual Studio C++ tools, and Python with Pillow and NumPy. The script downloads Blood for you.

```sh
git fetch origin pull/33/head && git switch --detach FETCH_HEAD
./construir.sh compilar   # create lyrk.exe
```

**Still missing:** testing the package inside the Unity editor, and running on Linux and macOS.

## Credits and license

Third-party code and its licenses are listed in [AVISOS.md](AVISOS.md). LYRK itself has no license yet.
