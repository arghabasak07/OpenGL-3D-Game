# OpenGL Game

Small first/third/top-down OpenGL prototype written in Python using PyOpenGL and GLUT. Explore a voxel-like world, break tree blocks, fire bullets and fend off spawning enemies.

## Features
- Procedural block world with trees and leaves
- First-person, third-person and top-down camera modes
- Breakable tree/leaf blocks (collect "bullets" by breaking)
- Fire bullets to destroy enemies or blocks
- Simple enemy AI that approaches the player
- On-screen HUD with stats and controls

## Requirements
- Python 3.7+
- PyOpenGL
- PyOpenGL_accelerate (optional, recommended)
- A working GLUT implementation (freeglut or the platform GLUT)

Install Python packages:
pip install PyOpenGL PyOpenGL_accelerate

On Linux you may need:
sudo apt install freeglut3-dev

On Windows, ensure a GLUT implementation (freeglut DLL) is available or use a Python distribution that bundles it.

## Running
1. Place the game file (e.g. `OpenGL game.py`) in a folder.
2. From that folder run:
python "OpenGL game.py"

If the filename contains spaces, wrap it in quotes as shown.

## Controls
- W/A/S/D : Move
- Mouse (locked): Look around
- Left click : Break targeted tree/leaf block
- Right click or C : Cycle camera view (First / Third / Top-down)
- SPACE : Fire bullet (also attempts a small jump if standing on a block)
- TAB : Toggle mouse lock / cursor
- ESC : Quit
- R : Restart after "GAME OVER"

HUD shows bullets available (from breaking blocks), active bullets and enemy count.

## Project structure
- OpenGL game.py — main game source (single-file prototype)

## Notes & Troubleshooting
- Ensure GLUT is installed and available to PyOpenGL (missing GLUT results in import/run errors).
- Performance depends on the system and Python OpenGL drivers.
- The game is a small educational prototype; feel free to modify constants near the top of the source to change world size, tree count, enemy spawn rate, etc.

## License
MIT License — free to adapt and redistribute. Attribution appreciated.