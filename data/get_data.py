"""Downloads the Statlog German Credit data from UCI.

The dataset is small and public, and it is already committed in this
folder as german.data, so you only need this if that file goes missing.
It pulls the official zip from the UCI Machine Learning Repository and
pulls german.data out of it.

Run it with:  python data/get_data.py
"""

import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/144/statlog+german+credit+data.zip"
HERE = Path(__file__).resolve().parent


def main():
    print(f"Downloading {URL}")
    with urllib.request.urlopen(URL) as response:
        blob = response.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        # the zip has a few files in it, german.data is the one I use
        with z.open("german.data") as source:
            (HERE / "german.data").write_bytes(source.read())
    print("Saved data/german.data")


if __name__ == "__main__":
    main()
