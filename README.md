# Trivia VNC — Dockerized Client/Server Trivia Game 
Author: Ilai Sirak

Provided instuctions: Develop a client/server application using Docker containers. This can be based on what you
did in the client/server assignment. The difference is that you will run the client/server in containers
and explore how to establish a connection between them. You can use any programming language
of your choice.

Solution: This project is a simple trivia game built with two Docker containers that talk to each other over a Docker Compose network. The idea is to demonstrate real container-to-container communication — the server isn't accessible from the host at all, so the only way to play is through the client container.

I came up with the idea to make a trivia game, and after some advice from ChatGPT (https://chatgpt.com/share/e/69a66dcf-e4d4-8003-b8cb-eca1fe86533e) decided on my tools and framework stack. 

*You view everything in a browser via -[noVNC](http://localhost:6080/vnc.html?resize=scale&autoconnect=true). There's nothing to install except Docker.*

---

## How It Works

There are two containers:

**Server** — A small Flask API that holds 15 trivia questions. It picks a random question, checks your answer, keeps track of your streak, and tells you when you've won (3 correct in a row).

**Client** — A Tkinter GUI app running inside a virtual desktop. The container runs Xvfb (a fake screen), Fluxbox (a tiny window manager), a VNC server, and noVNC so you can see it all in your browser. The trivia GUI connects to the server using `http://server:5000` — that's the Docker Compose DNS name, not a hardcoded IP.

Ensuring container-container communication: the server's port 5000 is never published to the host. You can't reach it from your machine. Only the client container can talk to it, through the internal Compose network. The only port published to your machine is 6080 for the noVNC browser viewer.

```
Browser (your machine)
    |
    | localhost:6080  (noVNC viewer)
    v
[ client container ]  ---http://server:5000--->  [ server container ]
    Tkinter GUI                                      Flask API
    virtual desktop                                  15 questions
    noVNC                                            streak tracking
```

---

## What's in the Project

```
ClientServerDocker/
  docker-compose.yml            # ties everything together

  server/
    Dockerfile                  # python:3.11-slim, Flask, curl for healthcheck
    requirements.txt            # flask
    app/
      main.py                   # the API — 4 endpoints
      questions.json            # 15 trivia questions

  client/
    Dockerfile                  # theasp/novnc base + Python + Tkinter
    requirements.txt            # requests
    supervisord-trivia.conf     # tells supervisord to run our GUI app
    app/
      gui_main.py               # the Tkinter client
```

---

## The Two Dockerfiles

### Server

Starts from `python:3.11-slim`, installs `curl` (only needed for the healthcheck), copies the Flask app in, and runs it. The healthcheck pings `/status` every 10 seconds so the client container knows when it's safe to start.

### Client

Extends `theasp/novnc`, which already bundles Xvfb, Fluxbox, x11vnc, websockify, and noVNC — all managed by supervisord. On top of that, it installs Python 3, pip, and Tkinter, then copies in our GUI app. The `supervisord-trivia.conf` file registers the GUI as another supervised process, so it starts alongside everything else and gets restarted if it crashes. `RUN_XTERM=no` disables the default terminal window that comes with the base image since we don't need it.

---

## Running It

You need Docker Desktop installed and running. That's it.

```powershell
cd ClientServerDocker
docker compose up -d --build
```

Then open this in your browser:

```
http://localhost:6080/vnc.html?resize=scale&autoconnect=true
```

You should see the trivia game filling the screen. Pick answers, get 3 right in a row, and you win. Hit "Play Again" to go again.

To shut it down:

```powershell
docker compose down
```

To rebuild after changing code:

```powershell
docker compose up -d --build
```

---

## What You Should See

After running `docker compose up -d --build`:

- `docker compose ps` shows both containers up, with the server marked as "healthy"
- The browser shows a virtual desktop with the trivia game running fullscreen
- Answering questions updates the streak counter
- 3 correct in a row shows a win screen
- Play Again resets everything

---

## Testing & Verification

The server port is NOT reachable from the host machine — trying to access `localhost:5000` will time out or refuse the connection. That's intentional. The only way to reach the server is from inside the Docker network.

All logs are viewable directly in Docker Desktop under the Containers tab, or via `docker compose logs` in the terminal. Below are screenshots showing the containers running and communicating.

**Containers running:**

![alt text](image.png)

**Server logs showing incoming requests from the client:**

![alt text](image-1.png)

**Client logs**

![alt text](image-2.png)

**Game running in noVNC:**

![alt text](image-3.png)

**Win screen:**

![alt text](image-4.png)

### Healthcheck

The server should show `Up (healthy)` in Docker Desktop or `docker compose ps`. The client has `depends_on: condition: service_healthy`, so it won't start until the server passes its healthcheck. This prevents the GUI from crashing on startup because the server isn't ready yet.

---

## Tools & Technologies

- **Docker / Docker Compose** — container runtime and orchestration
- **Python 3.11 / Flask** — server API
- **Python 3 / Tkinter** — client GUI
- **requests** — HTTP client library used by the GUI
- **theasp/novnc** — base image providing the full virtual desktop + VNC + noVNC stack
- **supervisord** — process manager inside the client container
- **Xvfb** — virtual X11 display (no monitor needed)
- **x11vnc** — VNC server
- **noVNC + websockify** — makes the VNC stream viewable in a browser

---

## Final Reflections
See testing above*

Overall, thankfully, the development of this project went fairly smoothly. The biggest hurdle was the client app crashing when re-composing/restaring containers. This was fixed by implementing retries for startup ordering. As of initial commit this gets done 30 times @ 2 second delay. 

## References

1. Docker Compose Networking — https://docs.docker.com/compose/networking/
2. Docker Compose File Reference — https://docs.docker.com/compose/compose-file/
3. Dockerfile Reference — https://docs.docker.com/engine/reference/builder/
4. theasp/novnc (Docker Hub) — https://hub.docker.com/r/theasp/novnc
5. noVNC — https://novnc.com/info.html
6. Supervisord — http://supervisord.org/configuration.html
7. Flask — https://flask.palletsprojects.com/
8. Python tkinter — https://docs.python.org/3/library/tkinter.html
9. Python requests — https://docs.python-requests.org/
10. Python logging — https://docs.python.org/3/library/logging.html
11. ChatGPT conversation (CSUS account required to view) - https://chatgpt.com/share/e/69a66dcf-e4d4-8003-b8cb-eca1fe86533e