FROM python:3.12-bookworm
USER root
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl git sudo python3 python3-pip build-essential openjdk-17-jdk \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/bash developer \
    && echo 'developer ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/developer \
    && chmod 0440 /etc/sudoers.d/developer \
    && su - developer -c "curl -fsSL https://chatgpt.com/codex/install.sh | bash" \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get update && apt-get install -y --no-install-recommends nodejs \
    && npm install -g @github/copilot \
    && printf '%s\n' '#!/bin/sh' 'if [ "$1" = "--yolo" ]; then shift; exec /home/developer/.local/bin/codex --dangerously-bypass-approvals-and-sandbox "$@"; fi' 'exec /home/developer/.local/bin/codex "$@"' > /usr/local/bin/codex \
    && chmod 0755 /usr/local/bin/codex \
    && mkdir -p /home/developer/.cache /home/developer/.local /home/developer/.nuget/packages /home/developer/.dotnet \
    && chown -R developer:developer /home/developer \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace/project
USER root
ENV PATH=/usr/local/bin:/home/developer/.local/bin:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
CMD ["bash"]
