FROM theasp/novnc:latest

# Install Python 3, pip, and Tkinter on top of the base noVNC image
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
        python3-tk && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

# Copy the GUI application
COPY app/ /trivia/

# Add supervisord config for the trivia GUI
COPY supervisord-trivia.conf /app/conf.d/trivia.conf

EXPOSE 8080
