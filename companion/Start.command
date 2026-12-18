#!/bin/bash
cd "$(dirname "$0")" || exit 1
python3 deck.py
read -rp 'Press Return to close.'
