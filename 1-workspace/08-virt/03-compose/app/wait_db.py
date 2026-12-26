"""起動したらすぐ DB（db:5432）に1回だけつなぐ。つながらなければ終了コード 1。"""

import socket
import sys
import time

t = time.time()
try:
    socket.create_connection(("db", 5432), timeout=2).close()
    print(f"connected after {time.time() - t:.3f}s")
except OSError as e:
    print(f"failed: {e.__class__.__name__}: {e}")
    sys.exit(1)
