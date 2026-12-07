import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen


def run(binary, directory, *args):
    return subprocess.check_output([binary, *args], cwd=directory, text=True).strip()


def check_jpeg(binary, directory, name, width, height):
    assert (directory / name).read_bytes().startswith(b"\xff\xd8")
    run(binary, directory, "rawsave", name, "decoded.rgb")
    assert (directory / "decoded.rgb").stat().st_size == width * height * 3
    run(binary, directory, "getpoint", name, str(width - 1), str(height - 1))
    assert float(run(binary, directory, "deviate", name)) > 1


binary = Path(sys.argv[1]).resolve()
binary.chmod(0o755)
versions = dict(line.split("=", 1) for line in Path("versions.properties").read_text().splitlines())
with TemporaryDirectory() as temp:
    directory = Path(temp)
    version = run(binary, directory, "--version")
    assert version == "vips-" + versions["VERSION_VIPS"], version
    url = "https://raw.githubusercontent.com/strukturag/libheif/12a259a5882dd99d45ec5fc77e296a3b620d1e2e/examples/example.heic"
    with urlopen(url, timeout=60) as response:
        data = response.read()
    assert hashlib.sha256(data).hexdigest() == "7f8b363e4936c0666a25f64f3a92fda10bd8e5453be4592530b65a55dd98f3f2"
    (directory / "example.heic").write_bytes(data)
    run(binary, directory, "copy", "example.heic", "full.jpg")
    check_jpeg(binary, directory, "full.jpg", 1280, 854)
    for x, y, rgb in [(100, 100, (147, 159, 181)), (300, 300, (252, 254, 254)), (600, 400, (55, 41, 46))]:
        actual = run(binary, directory, "getpoint", "full.jpg", str(x), str(y)).split()
        assert len(actual) == 3 and all(abs(float(a) - b) < 28 for a, b in zip(actual, rgb)), actual
    run(binary, directory, "thumbnail", "example.heic", "thumb.jpg[Q=70]", "720", "--size", "down")
    check_jpeg(binary, directory, "thumb.jpg", 720, 480)
    print(f"{binary.name} ({version}) passed HEIC conversion and thumbnail checks")
