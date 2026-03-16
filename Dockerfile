FROM node:20

WORKDIR /app

RUN apt-get update && apt-get install -y \
    python3 python3-pip python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Venv + Python deps
COPY requirements.txt .
RUN python3 -m venv venv \
    && venv/bin/pip install --upgrade pip \
    && venv/bin/pip install -r requirements.txt \
    && ln -sf venv/bin/streamlit /usr/local/bin/streamlit

# Node
COPY package*.json ./
RUN npm install
RUN npm install hardhat@2.22.10

COPY . .

CMD ["bash"]
