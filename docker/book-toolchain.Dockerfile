FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=UTC \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PATH="/opt/toolchain-venv/bin:${PATH}"

RUN apt-get -qq update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        pandoc \
        texlive-xetex \
        texlive-latex-extra \
        texlive-lang-german \
        texlive-fonts-recommended \
        fonts-noto-core \
        fonts-noto-extra \
        fonts-dejavu-core \
        fonts-lmodern \
        poppler-utils \
        python3-venv \
    && python3 -m venv /opt/toolchain-venv \
    && /opt/toolchain-venv/bin/pip install --no-cache-dir -q PyMuPDF==1.26.6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work

# Read the pinned source commit and lab inputs from Git during publication.
RUN apt-get -qq update \
    && apt-get install -y --no-install-recommends git \
    && git --version \
    && rm -rf /var/lib/apt/lists/*
