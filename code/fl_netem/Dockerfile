FROM python:3.13-slim
RUN apt-get update && apt-get install -y iproute2 iputils-ping
RUN pip install flwr==1.46.0 scikit-learn==1.9.1 numpy==2.3.5
WORKDIR /app
COPY utils.py netem.py fl_server.py fl_client.py /app/
