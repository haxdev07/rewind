# Rewind

A time-travel debugger for Python. Run a script once, scrub through it, and click a value to see what caused it.

## Try it

    python -m rewind examples/buggy_cart.py
    # open rewind.html, drag to the end, click `total`

## Test

    python -m unittest discover tests

## Current limits

- Single file, single thread
- Causes are linked by the variable names on each line, so the chain is approximate
- Return values are linked through the names on the `return` line
- Stops recording after 5000 steps

## Roadmap

- Precise dependencies from bytecode
- Exception and attribute tracking
- Multi-file projects
- Overhead and memory benchmarks

Built by Hax, with AI assistance from Claude.
