# WhatWeb publishes no image of its own, so this installs Debian's package.
FROM debian:stable-slim@sha256:09afc6087a444deec19abd798c3329eb75ced50e45e37455e4fe638ef4bc84db
RUN apt-get update && apt-get install -y --no-install-recommends whatweb && rm -rf /var/lib/apt/lists/*
ENTRYPOINT ["whatweb"]
