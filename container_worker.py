"""Image-only preflight and fixed pytest entry point."""
import os
from pathlib import Path
import socket
import subprocess
import sys


def isolated():
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines())
    return (os.getuid() == 65534 and os.getgid() == 65534
            and int(status["NoNewPrivs"]) == 1 and int(status["CapEff"], 16) == 0
            and all(os.statvfs(path).f_flag & os.ST_RDONLY for path in ("/", "/fixture"))
            and {name for _, name in socket.if_nameindex()} == {"lo"}
            and not Path("/var/run/docker.sock").exists())


if __name__ == "__main__":
    if not isolated():
        sys.exit(78)
    result = subprocess.run([sys.executable, "-B", "-m", "pytest", *sys.argv[1:]],
                            stdout=subprocess.DEVNULL, timeout=35)
    sys.stdout.buffer.write(Path("/tmp/report.xml").read_bytes())
    sys.exit(result.returncode)
