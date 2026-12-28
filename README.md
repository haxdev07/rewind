# Rewind

A time-travel debugger for Python. Run a script once, scrub through it, and click a value to see what caused it.

## Install

    pip install git+https://github.com/haxdev07/rewind.git

## Try it

From a clone of this repo:

    python -m rewind examples/buggy_cart.py
    # open rewind.html, drag to the end, click `total`

Your own script, keeping the last 20000 steps and passing arguments:

    python -m rewind --steps 20000 myscript.py arg1 arg2

## What it does

- Keeps the latest 5000 steps, with memory bounded for long loops
- Shows variables of the functions active at each step
- Summarises large arrays and containers
- Search, previous change and next change
- Writes the report after errors, `sys.exit()` and Ctrl+C

## Test

    python -m unittest discover tests

## Current limits

- One file, main thread only
- Causes are linked by the variable names on each line, so the chain is approximate
- Changes to globals made inside a function are not recorded
- Changes deep inside large arrays or containers can be missed
- Recording slows down tight loops

## Roadmap

- Exact cause tracking from bytecode
- Multi-file projects
- Overhead and memory benchmarks

Built by Hax, with AI assistance from Claude.
