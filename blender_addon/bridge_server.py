"""
Bridge Server running on background thread for Blender AI Agent Addon.
"""

import socket
import threading
import json
import queue
import bpy
from blender_addon.executor import execute_payload

_server_thread = None
_server_running = False
_task_queue = queue.Queue()
_response_events = {}
_response_data = {}

def _timer_callback():
    """Main thread timer callback to process queued execution requests."""
    while not _task_queue.empty():
        task_id, payload = _task_queue.get()
        result = execute_payload(payload)
        _response_data[task_id] = result
        if task_id in _response_events:
            _response_events[task_id].set()
    return 0.05  # Re-run every 50ms

def start_server(host="127.0.0.1", port=9876):
    global _server_thread, _server_running
    if _server_running:
        return "Server is already running."

    _server_running = True
    if not bpy.app.timers.is_registered(_timer_callback):
        bpy.app.timers.register(_timer_callback)

    _server_thread = threading.Thread(target=_run_socket_listener, args=(host, port), daemon=True)
    _server_thread.start()
    return f"Bridge server started on {host}:{port}"

def stop_server():
    global _server_running
    _server_running = False
    if bpy.app.timers.is_registered(_timer_callback):
        bpy.app.timers.unregister(_timer_callback)
    return "Bridge server stopped."

def is_running():
    return _server_running

def _run_socket_listener(host, port):
    global _server_running
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((host, port))
    server_sock.listen(5)
    server_sock.settimeout(1.0)

    task_counter = 0

    while _server_running:
        try:
            conn, addr = server_sock.accept()
        except socket.timeout:
            continue
        except Exception:
            break

        with conn:
            conn.settimeout(10.0)
            try:
                data = conn.recv(65536).decode("utf-8")
                if not data:
                    continue
                payload = json.loads(data)
                
                task_counter += 1
                task_id = task_counter
                event = threading.Event()
                _response_events[task_id] = event

                # Enqueue task for main-thread execution
                _task_queue.put((task_id, payload))

                # Wait for main thread to finish task execution
                event_signaled = event.wait(timeout=15.0)
                if event_signaled:
                    result = _response_data.pop(task_id, "No result returned.")
                else:
                    result = "Execution timeout on Blender main thread."

                _response_events.pop(task_id, None)
                conn.sendall(result.encode("utf-8"))

            except Exception as e:
                conn.sendall(f"Bridge server error: {str(e)}".encode("utf-8"))

    server_sock.close()
