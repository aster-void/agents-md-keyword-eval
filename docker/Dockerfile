FROM node:24-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates ripgrep \
 && rm -rf /var/lib/apt/lists/*
RUN npm install -g @anthropic-ai/claude-code@2.1.328
# fixture の devDependencies。work/node_modules から symlink する
RUN npm install --prefix /opt/deps @types/node@24 typescript@5
COPY entry.sh /entry.sh
# /out (bind mount) に書けるようにホストの uid/gid に合わせる
ARG UID=1000
ARG GID=1000
RUN usermod -u "$UID" -g "$GID" node && chown -R node /home/node
USER node
RUN git config --global user.name eval && git config --global user.email eval@localhost
ENTRYPOINT ["/entry.sh"]
