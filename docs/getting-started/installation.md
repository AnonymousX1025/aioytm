# Installation

aioytm needs **Python 3.11 or newer**. Its only required dependency is
[`aiohttp`](https://docs.aiohttp.org/).

=== "pip"

    ```bash
    pip install aioytm
    ```

=== "uv"

    ```bash
    uv add aioytm
    ```

=== "Poetry"

    ```bash
    poetry add aioytm
    ```

## Faster JSON parsing (optional)

Artist pages and large playlists come back as JSON responses of up to a few
megabytes. The `speed` extra installs [`orjson`](https://github.com/ijl/orjson),
which aioytm then uses automatically to parse them:

```bash
pip install "aioytm[speed]"
```

Nothing else changes — if `orjson` is missing, the standard library's `json`
module is used.

## Checking the installation

```python
import aioytm

print(aioytm.__version__)
```

Next: [Quickstart](quickstart.md).
