# Lynk

Lynk is a lightweight LAN chat and file-sharing tool built from scratch with raw Python sockets — no web framework, no external libraries. It was built as a course project to explore low-level networking: manually parsing HTTP-style requests, managing sockets, and building a simple client-server protocol from the ground up.

Inspired by the general idea behind tools like `LocalSend` — send text and files to other devices on the same network — but implemented at the socket level rather than using existing libraries.

## Features

- Create or join a password-protected "room" to chat with others on the same network
- Send and receive text messages
- Upload and download files between clients
- Command-line client (`Client.py`) and a Tkinter GUI client (`Ui.py`)
- Simple polling-based sync — no external dependencies required

## How it works

- `Server.py` listens on a TCP port and speaks a minimal, HTTP-inspired request/response protocol (hand-parsed — not a full HTTP implementation).
- Rooms are identified by a password string. Joining/creating a room, sending messages, and uploading/downloading files are all done via simple `GET`/`POST` requests with query parameters.
- Messages and files are stored **in memory** on the server, keyed by room. Clients periodically poll `/poll?since=<n>` to fetch anything new since their last check.
- Two client options:
  - `Client.py` — a terminal client using simple `/commands`
  - `Ui.py` — a Tkinter GUI with the same functionality

## Requirements

- Python 3.x (standard library only — no pip installs needed)
- Tkinter (bundled with most Python installs; on some Linux distros you may need `sudo apt install python3-tk`)

## Installation

```bash
git clone https://github.com/<your-username>/lynk.git
cd lynk
```

No dependencies to install — everything uses Python's standard library.

## Usage

**1. Start the server** (on the machine that will host the room):

```bash
python Server.py
```

By default it listens on `0.0.0.0:8080`, so it's reachable by any device on the same LAN.

**2. Connect with the CLI client:**

```bash
python Client.py
```

You'll be prompted for a server IP (leave blank for localhost). Available commands:

```
/create <password> <yourname>      create a room
/join   <password> <yourname>      join an existing room
/send   <message>                  send a chat message
/upload <filepath>                 upload a file
/download <idx> <savepath>         download file by index
/poll                              show new messages since last poll
/quit                              exit
```

**2 (alt). Or connect with the GUI:**

```bash
python Ui.py
```

Enter the server IP, a room password, and your name, then create or join a room. The GUI auto-polls for new messages/files every 1.5 seconds and shows a **Download** button next to shared files.

## Known limitations

This was built to learn networking fundamentals, not to be production-ready. A few things to know before relying on it:

- **No encryption.** Traffic (including room passwords) is sent in plaintext. Don't use this over an untrusted network or for sensitive data.
- **Password ≠ real authentication.** Room "passwords" are just plain identifiers with no hashing or session tokens.
- **Single-threaded server.** One client is handled at a time; a slow client can block others.
- **No persistence.** All rooms, messages, and files live in memory and are lost when the server restarts.
- **Minimal input escaping.** Messages/filenames containing `&`, `=`, or `%` may not round-trip correctly through the query string.

Contributions or forks that address any of the above are welcome.

## License

This project is licensed under the MIT License. See [`LICENSE.md`](LICENSE.md) for details.