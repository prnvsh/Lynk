import socket

HOST = "0.0.0.0"
PORT = 8080
ENCODE = "utf-8"
BUFFER_SIZE = 4096

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

server_socket.bind((HOST, PORT))
server_socket.listen(5)

print("Server listening on port", PORT)

rooms = {}
files = {}

while True:
    client_socket, addr = server_socket.accept()
    print("Connection from", addr)

    data = b""
    while b"\r\n\r\n" not in data:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        data += chunk

    if b"\r\n\r\n" in data:
        sep = data.index(b"\r\n\r\n")
        header_bytes = data[:sep]
        body_bytes = data[sep + 4:]
    else:
        header_bytes = data
        body_bytes = b""

    request_text = header_bytes.decode(ENCODE)

    lines = request_text.split("\r\n")
    request_line = lines[0]

    parts = request_line.split(" ")
    method = parts[0]
    full_path = parts[1]

    content_length = 0
    for line in lines[1:]:
        if line.startswith("Content-Length:"):
            content_length = int(line.split(":")[1].strip())

    while len(body_bytes) < content_length:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        body_bytes += chunk

    if "?" in full_path:
        path_parts = full_path.split("?")
        path = path_parts[0]
        query = path_parts[1]
    else:
        path = full_path
        query = ""

    params = {}
    if query != "":
        pairs = query.split("&")
        for p in pairs:
            kv = p.split("=", 1)
            if len(kv) == 2:
                params[kv[0]] = kv[1]
            else:
                params[kv[0]] = ""

    response_body = ""
    response_body_bytes = b""

    if path == "/create":
        pwd = params.get("pwd", "")
        if pwd == "":
            response_body = "ERROR"
        elif pwd in rooms:
            response_body = "EXISTS"
        else:
            rooms[pwd] = []
            files[pwd] = []
            response_body = "OK"
            print("Room created:", pwd)

    elif path == "/join":
        pwd = params.get("pwd", "")
        if pwd in rooms:
            response_body = "OK"
        else:
            response_body = "NO"

    elif path == "/send":
        pwd = params.get("pwd", "")
        name = params.get("name", "").replace("+", " ")
        msg = params.get("msg", "").replace("+", " ")
        if pwd in rooms:
            rooms[pwd].append("MSG:" + name + ":" + msg)
            response_body = "OK"
            print("[" + pwd + "] " + name + ": " + msg)
        else:
            response_body = "NO"

    elif path == "/poll":
        pwd = params.get("pwd", "")
        since_str = params.get("since", "0")
        since = int(since_str)
        if pwd in rooms:
            new_items = rooms[pwd][since:]
            total = len(rooms[pwd])
            response_body = str(total) + "\n" + "\n".join(new_items)
        else:
            response_body = "0\n"

    elif path == "/upload":
        pwd = params.get("pwd", "")
        name = params.get("name", "").replace("+", " ")
        filename = params.get("filename", "").replace("+", " ")
        if pwd in rooms:
            file_idx = len(files[pwd])
            files[pwd].append((filename, body_bytes))
            rooms[pwd].append("FILE:" + name + ":" + filename + ":" + str(file_idx))
            response_body = "OK"
            print("[" + pwd + "] " + name + " uploaded " + filename)
        else:
            response_body = "NO"

    elif path == "/download":
        pwd = params.get("pwd", "")
        idx_str = params.get("idx", "0")
        idx = int(idx_str)
        if pwd in files and idx < len(files[pwd]):
            response_body_bytes = files[pwd][idx][1]
        else:
            response_body = ""

    else:
        response_body = "404"

    if response_body_bytes:
        content_length = len(response_body_bytes)
    else:
        content_length = len(response_body)

    response = "HTTP/1.1 200 OK\r\n"
    response += "Content-Type: application/octet-stream\r\n"
    response += "Content-Length: " + str(content_length) + "\r\n"
    response += "\r\n"

    client_socket.sendall(response.encode(ENCODE))

    if response_body_bytes:
        client_socket.sendall(response_body_bytes)
    else:
        client_socket.sendall(response_body.encode(ENCODE))

    client_socket.close()