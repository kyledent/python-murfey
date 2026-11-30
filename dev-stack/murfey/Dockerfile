# Murfey server and instrument server for local development.
# Unlike Dockerfiles/murfey-server this leaves out IMOD and the optional installers,
# and installs the same extras as CI so the same image can run the test suite.
#
# The Murfey source is passed in as the named build context 'murfey_src', so the
# stack can be built against any checkout (see MURFEY_SOURCE in compose.yaml).

FROM docker.io/library/python:3.12-slim-bookworm

RUN \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        git \
        libpq-dev && \
    rm -rf /var/lib/apt/lists/*

RUN \
    --mount=type=bind,from=murfey_src,source=.,target=/mnt/python-murfey \
    cp -r /mnt/python-murfey /tmp/python-murfey && \
    python -m pip install --no-cache-dir "/tmp/python-murfey[cicd,server,developer,sxt]" && \
    # Password logins hash with bcrypt through passlib, which Murfey does not install
    python -m pip install --no-cache-dir bcrypt && \
    rm -rf /tmp/python-murfey

COPY init_stack.py demo_cassette_layout.py /opt/dev-stack/
