import socket

HOST = ""
PORT = 8080
ENCODE = "utf-8"
BUFFER_SIZE = 4096
TIMEOUT = 5

server_host = input("Server IP (123.2.3.2 blank for localhost): ")
if server_host == "":
    server_host = HOST
server_port = PORT

my_pwd = ""
my_name = ""
last_seen = 0

print("")
print("Commands:")
print("  /create <password> <yourname>      create a room")
print("  /join   <password> <yourname>      join an existing room")
print("  /send   <message>                  send a chat message")
print("  /upload <filepath>                 upload a file")
print("  /download <idx> <savepath>         download file by index")
print("  /poll                              show new messages since last poll")
print("  /quit                              exit")
print("")

def connect_to_server(request_str):
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(TIMEOUT)
        client_socket.connect((server_host, server_port))
        client_socket.sendall(request_str.encode(ENCODE))

        data = b""
        while True:
            chunk = client_socket.recv(BUFFER_SIZE)
            if not chunk:
                break
            data += chunk
        client_socket.close()
        return data
    except socket.timeout:
        print("Error: Connection timeout. Is the server running?")
        return None
    except ConnectionRefusedError:
        print("Error: Connection refused. Server not running on " + server_host + ":" + str(server_port))
        return None
    except Exception as e:
        print("Error: " + str(e))
        return None

while True:
    cmd = input("> ")

    if cmd == "/quit":
        break

    elif cmd.startswith("/create "):
        parts = cmd.split(" ", 2)
        if len(parts) < 3:
            print("Usage: /create <password> <yourname>")
            continue
        pwd = parts[1]
        name = parts[2]

        request = "GET /create?pwd=" + pwd + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "\r\n"

        data = connect_to_server(request)
        if data is None:
            continue

        response_text = data.decode(ENCODE)
        response_parts = response_text.split("\r\n\r\n")
        body = response_parts[1]

        if body == "OK":
            my_pwd = pwd
            my_name = name
            last_seen = 0
            print("Room created. You are in.")
        elif body == "EXISTS":
            print("That room already exists. Use /join instead.")
        else:
            print("Could not create room.")

    elif cmd.startswith("/join "):
        parts = cmd.split(" ", 2)
        if len(parts) < 3:
            print("Usage: /join <password> <yourname>")
            continue
        pwd = parts[1]
        name = parts[2]

        request = "GET /join?pwd=" + pwd + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "\r\n"

        data = connect_to_server(request)
        if data is None:
            continue

        body = data.decode(ENCODE).split("\r\n\r\n")[1]
        if body == "OK":
            my_pwd = pwd
            my_name = name
            last_seen = 0
            print("Joined room.")
        else:
            print("Wrong password / room not found.")

    elif cmd.startswith("/send "):
        if my_pwd == "":
            print("Join or create a room first.")
            continue
        msg = cmd[6:]
        msg_safe = msg.replace(" ", "+")
        name_safe = my_name.replace(" ", "+")

        request = "GET /send?pwd=" + my_pwd + "&name=" + name_safe + "&msg=" + msg_safe + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "\r\n"

        data = connect_to_server(request)
        if data is not None:
            print("(sent)")

    elif cmd.startswith("/upload "):
        if my_pwd == "":
            print("Join or create a room first.")
            continue
        filepath = cmd[8:]

        try:
            f = open(filepath, "rb")
            file_bytes = f.read()
            f.close()
        except:
            print("Could not open that file.")
            continue

        if "/" in filepath:
            filename = filepath.split("/")[-1]
        elif "\\" in filepath:
            filename = filepath.split("\\")[-1]
        else:
            filename = filepath
        filename_safe = filename.replace(" ", "+")
        name_safe = my_name.replace(" ", "+")

        request = "POST /upload?pwd=" + my_pwd + "&name=" + name_safe
        request += "&filename=" + filename_safe + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "Content-Length: " + str(len(file_bytes)) + "\r\n"
        request += "\r\n"

        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.settimeout(TIMEOUT)
            client_socket.connect((server_host, server_port))
            client_socket.sendall(request.encode(ENCODE))
            client_socket.sendall(file_bytes)

            data = b""
            while True:
                chunk = client_socket.recv(BUFFER_SIZE)
                if not chunk:
                    break
                data += chunk
            client_socket.close()
            print("(file uploaded)")
        except socket.timeout:
            print("Error: Connection timeout while uploading.")
        except Exception as e:
            print("Error uploading file: " + str(e))

    elif cmd.startswith("/download "):
        parts = cmd.split(" ", 2)
        if len(parts) < 3:
            print("Usage: /download <idx> <savepath>")
            continue
        idx = parts[1]
        savepath = parts[2]

        request = "GET /download?pwd=" + my_pwd + "&idx=" + idx + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "\r\n"

        data = connect_to_server(request)
        if data is None:
            continue

        if b"\r\n\r\n" in data:
            sep = data.index(b"\r\n\r\n")
            file_bytes = data[sep + 4:]
        else:
            file_bytes = b""

        if file_bytes == b"":
            print("File not found.")
            continue

        f = open(savepath, "wb")
        f.write(file_bytes)
        f.close()
        print("Saved to " + savepath)

    elif cmd == "/poll":
        if my_pwd == "":
            print("Join or create a room first.")
            continue

        request = "GET /poll?pwd=" + my_pwd + "&since=" + str(last_seen) + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n"
        request += "\r\n"

        data = connect_to_server(request)
        if data is None:
            continue

        body = data.decode(ENCODE).split("\r\n\r\n")[1]
        # body format:  "<total>\n<item1>\n<item2>..."
        body_lines = body.split("\n")
        total = int(body_lines[0])
        new_items = body_lines[1:]

        for item in new_items:
            if item.startswith("MSG:"):
                p = item.split(":", 2)
                if len(p) == 3:
                    print("[" + p[1] + "]: " + p[2])
            elif item.startswith("FILE:"):
                p = item.split(":", 3)
                if len(p) == 4:
                    print("[" + p[1] + "] shared file '" + p[2] + "' (idx " + p[3] + ")")
                    print("    -> use:  /download " + p[3] + " <savepath>")

        last_seen = total

    else:
        print("Unknown command. Type /quit to exit.")

print("bye")