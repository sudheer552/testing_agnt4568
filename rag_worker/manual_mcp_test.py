import socket
import json

def manual_init():
    host = "confluence_mcp"
    port = 8080
    
    init_req = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "manual-test", "version": "1.0"}
        }
    }
    
    print(f"Connecting to {host}:{port}...")
    try:
        with socket.create_connection((host, port), timeout=10) as sock:
            msg = json.dumps(init_req) + "\n"
            print(f"Sending: {msg.strip()}")
            sock.sendall(msg.encode())
            
            data = sock.recv(4096)
            print(f"Received: {data.decode()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    manual_init()
