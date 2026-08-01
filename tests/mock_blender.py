"""
Mock Blender socket server client for off-Blender testing and debugging.
"""

import socket
import threading
import json

class MockBlenderServer:
    def __init__(self, host="127.0.0.1", port=9876):
        self.host = host
        self.port = port
        self.server_sock = None
        self.running = False
        self.thread = None

    def start(self):
        self.running = True
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen(5)
        self.server_sock.settimeout(0.5)
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def _listen(self):
        while self.running:
            try:
                conn, _ = self.server_sock.accept()
            except socket.timeout:
                continue
            except Exception:
                break

            with conn:
                try:
                    data = conn.recv(65536).decode("utf-8")
                    payload = json.loads(data)
                    action = payload.get("action")

                    if action == "inspect_scene":
                        resp = json.dumps({
                            "active_object": "Cube",
                            "object_count": 1,
                            "objects": [{"name": "Cube", "type": "MESH", "location": [0,0,0]}]
                        })
                    elif action == "execute_code":
                        resp = "Code executed successfully on Mock Blender."
                    elif action == "capture_vision":
                        resp = "Mock viewport render captured."
                    else:
                        resp = "Unknown action on Mock Blender."

                    conn.sendall(resp.encode("utf-8"))
                except Exception as e:
                    conn.sendall(f"Mock error: {str(e)}".encode("utf-8"))

    def stop(self):
        self.running = False
        if self.server_sock:
            self.server_sock.close()
