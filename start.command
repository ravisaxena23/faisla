#!/bin/bash
# Double-click on a Mac to run Faisla.
cd "$(dirname "$0")" || exit 1
python3 start.py
read -r -p "Press Enter to close."
