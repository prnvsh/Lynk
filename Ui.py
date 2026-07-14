import socket
import tkinter as tk

HOST = "127.0.0.1"
PORT = 8080
ENCODE = "utf-8"
BUFFER_SIZE = 4096

server_host = HOST
server_port = PORT

my_pwd = ""
my_name = ""
last_seen = 0


def create_room():
    global my_pwd, my_name, last_seen, server_host

    server_host = host_entry.get()
    if server_host == "":
        server_host = HOST
    pwd = pwd_entry.get()
    name = name_entry.get()

    if pwd == "" or name == "":
        status_label.config(text="Password and name required.")
        return

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_host, server_port))
    request = "GET /create?pwd=" + pwd + " HTTP/1.1\r\n"
    request += "Host: localhost\r\n\r\n"
    client_socket.sendall(request.encode(ENCODE))

    data = b""
    while True:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        data += chunk
    client_socket.close()

    body = data.decode(ENCODE).split("\r\n\r\n")[1]

    if body == "OK":
        my_pwd = pwd
        my_name = name
        last_seen = 0
        show_chat_screen()
    elif body == "EXISTS":
        status_label.config(text="Room already exists. Try Join.")
    else:
        status_label.config(text="Could not create room.")


def join_room():
    global my_pwd, my_name, last_seen, server_host

    server_host = host_entry.get()
    if server_host == "":
        server_host = HOST
    pwd = pwd_entry.get()
    name = name_entry.get()

    if pwd == "" or name == "":
        status_label.config(text="Password and name required.")
        return

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_host, server_port))
    request = "GET /join?pwd=" + pwd + " HTTP/1.1\r\n"
    request += "Host: localhost\r\n\r\n"
    client_socket.sendall(request.encode(ENCODE))

    data = b""
    while True:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        data += chunk
    client_socket.close()

    body = data.decode(ENCODE).split("\r\n\r\n")[1]

    if body == "OK":
        my_pwd = pwd
        my_name = name
        last_seen = 0
        show_chat_screen()
    else:
        status_label.config(text="Wrong password / room not found.")


def send_message():
    global my_pwd, my_name
    msg = msg_entry.get()
    if msg == "":
        return

    msg_safe = msg.replace(" ", "+")
    name_safe = my_name.replace(" ", "+")

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_host, server_port))
    request = "GET /send?pwd=" + my_pwd + "&name=" + name_safe + "&msg=" + msg_safe + " HTTP/1.1\r\n"
    request += "Host: localhost\r\n\r\n"
    client_socket.sendall(request.encode(ENCODE))

    data = b""
    while True:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        data += chunk
    client_socket.close()

    msg_entry.delete(0, tk.END)


def send_file():
    global my_pwd, my_name
    filepath = file_entry.get()
    if filepath == "":
        return

    try:
        f = open(filepath, "rb")
        file_bytes = f.read()
        f.close()
    except:
        chat_box.insert(tk.END, "(could not open " + filepath + ")\n")
        chat_box.see(tk.END)
        return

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

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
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

    file_entry.delete(0, tk.END)


def download_file(idx, filename):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_host, server_port))
    request = "GET /download?pwd=" + my_pwd + "&idx=" + str(idx) + " HTTP/1.1\r\n"
    request += "Host: localhost\r\n\r\n"
    client_socket.sendall(request.encode(ENCODE))

    data = b""
    while True:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        data += chunk
    client_socket.close()

    if b"\r\n\r\n" in data:
        sep = data.index(b"\r\n\r\n")
        file_bytes = data[sep + 4:]
    else:
        file_bytes = b""

    if file_bytes == b"":
        chat_box.insert(tk.END, "(download failed)\n")
        chat_box.see(tk.END)
        return

    f = open(filename, "wb")
    f.write(file_bytes)
    f.close()

    chat_box.insert(tk.END, "(saved '" + filename + "' to current folder)\n")
    chat_box.see(tk.END)


def poll_messages():
    global last_seen

    if my_pwd == "":
        # not connected yet, try again later
        root.after(1500, poll_messages)
        return

    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((server_host, server_port))
        request = "GET /poll?pwd=" + my_pwd + "&since=" + str(last_seen) + " HTTP/1.1\r\n"
        request += "Host: localhost\r\n\r\n"
        client_socket.sendall(request.encode(ENCODE))

        data = b""
        while True:
            chunk = client_socket.recv(BUFFER_SIZE)
            if not chunk:
                break
            data += chunk
        client_socket.close()

        body = data.decode(ENCODE).split("\r\n\r\n")[1]
        body_lines = body.split("\n")
        total = int(body_lines[0])
        new_items = body_lines[1:]

        for item in new_items:
            if item.startswith("MSG:"):
                p = item.split(":", 2)
                if len(p) == 3:
                    chat_box.insert(tk.END, "[" + p[1] + "]: " + p[2] + "\n")

            elif item.startswith("FILE:"):
                p = item.split(":", 3)
                if len(p) == 4:
                    sender = p[1]
                    fname = p[2]
                    fidx = int(p[3])
                    chat_box.insert(tk.END, "[" + sender + "] shared file: " + fname + "  ")
                    btn = tk.Button(chat_box, text="Download",
                                    command=lambda i=fidx, n=fname: download_file(i, n))
                    chat_box.window_create(tk.END, window=btn)
                    chat_box.insert(tk.END, "\n")

        chat_box.see(tk.END)
        last_seen = total
    except:
        pass

    root.after(1500, poll_messages)


def show_chat_screen():
    for widget in root.winfo_children():
        widget.destroy()

    info_label = tk.Label(root, text="Connected to " + server_host + ":" + str(server_port) + "  as  " + my_name)
    info_label.place(x=10, y=10)

    global chat_box
    chat_box = tk.Text(root, height=20, width=70)
    chat_box.place(x=10, y=40)

    global msg_entry
    msg_label = tk.Label(root, text="Message:")
    msg_label.place(x=10, y=380)
    msg_entry = tk.Entry(root, width=50)
    msg_entry.place(x=80, y=380)
    send_btn = tk.Button(root, text="Send", command=send_message)
    send_btn.place(x=420, y=378)

    global file_entry
    file_label = tk.Label(root, text="File path:")
    file_label.place(x=10, y=420)
    file_entry = tk.Entry(root, width=50)
    file_entry.place(x=80, y=420)
    file_btn = tk.Button(root, text="Send File", command=send_file)
    file_btn.place(x=420, y=418)


root = tk.Tk()
root.title("LAN Chat & File Share")
root.geometry("520x470")

title_label = tk.Label(root, text="LAN Chat & File Share", font=("Arial", 14))
title_label.place(x=10, y=10)

host_label = tk.Label(root, text="Server IP:")
host_label.place(x=10, y=50)
host_entry = tk.Entry(root, width=30)
host_entry.insert(0, HOST)
host_entry.place(x=100, y=50)

pwd_label = tk.Label(root, text="Password:")
pwd_label.place(x=10, y=90)
pwd_entry = tk.Entry(root, width=30)
pwd_entry.place(x=100, y=90)

name_label = tk.Label(root, text="Your name:")
name_label.place(x=10, y=130)
name_entry = tk.Entry(root, width=30)
name_entry.place(x=100, y=130)

create_btn = tk.Button(root, text="Create Room", width=15, command=create_room)
create_btn.place(x=100, y=170)

join_btn = tk.Button(root, text="Join Room", width=15, command=join_room)
join_btn.place(x=240, y=170)

status_label = tk.Label(root, text="", fg="red")
status_label.place(x=10, y=210)

chat_box = None
msg_entry = None
file_entry = None

root.after(1500, poll_messages)

root.mainloop()