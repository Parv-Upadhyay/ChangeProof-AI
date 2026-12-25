FROM python:3.12-slim
COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt
ENV PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
COPY container_worker.py /worker.py
USER 65534:65534
