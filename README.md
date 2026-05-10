# Malloc Nuker

A tool to push the mallocs to their limit.

# How to use?
I recommend using `uv` to run the Malloc nuker.

Install `uv` with
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Run the program with
```bash
uv run main.py ./your_program
```

The `brut` mode will run the program and fail every malloc starting at the location that you want.

The `manual` mode fails all the mallocs in the list you give to Malloc Nuker. For example `1,5,10` will fail the 1st malloc, the 5th and the 10th malloc in your program.

You can give a file to Malloc Nuker that will be passed to your program as the stdin. It can be useful to test CLI applications.


# How does it work?

Malloc nuker has 2 parts: `libmemnuke.c`, a library that wraps the default malloc and free functions and `main.py` that is in charge of the CLI. The CLI part sends the list of the mallocs to kill using an environment variable. `libmemnuke.c` is compiled as a shared library and is injected in the program to replace the default malloc and free functions using the environment variable.