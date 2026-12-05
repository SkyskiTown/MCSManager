# Linux x86-64 Console adaptation. Shared locked build, no upstream self-update package.
FROM node:22-bookworm-slim AS builder
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends git python3 make g++ ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY . .
RUN npm ci --ignore-scripts && npm ci --prefix common && npm run build --prefix common && npm ci --prefix daemon && npm ci --prefix panel && npm ci --prefix frontend
RUN BUNDLE=1 npm run build --prefix daemon && BUNDLE=1 npm run build --prefix panel && npm run build --prefix frontend
RUN mkdir -p /bundle/daemon/lib /bundle/web/public && \
    cp daemon/production/app.js daemon/production/app.js.map daemon/package.json daemon/package-lock.json /bundle/daemon/ && \
    cp panel/production/app.js panel/production/app.js.map panel/package.json panel/package-lock.json /bundle/web/ && \
    cp -a frontend/dist/. /bundle/web/public/ && \
    cp LICENSE SKYSKI-COMPATIBILITY.md /bundle/
RUN set -eu; cd /bundle/daemon/lib; \
    for name in file_zip_linux_x64 7z_linux_x64 7z-extra-license.txt 7z-unix-license.txt; do curl -fL --retry 3 -o "$name" "https://github.com/MCSManager/Zip-Tools/releases/download/v1.0.2/$name"; done; \
    curl -fL --retry 3 -o pty_linux_x64 https://github.com/MCSManager/PTY/releases/download/latest/pty_linux_x64; \
    printf '%s\n' \
      '2379d803d1ce443f5447ec3dd7794ce4d5f1c4199885ac5137907c2866b040d5  file_zip_linux_x64' \
      'a1860fdf0d6ec395e0e277e5222e9aa488747db4aa5c87d1ec879a0916ba0b2f  7z_linux_x64' \
      'c6139b0a3080fdef173b162d794260b67675371f4845b2213d8aaadb13a4d790  7z-extra-license.txt' \
      '99df5a516035baca9f2e8095977599d4a4340f58ba900f870238943996014f53  7z-unix-license.txt' \
      'bbdfc8a5d0f57493e78c64bca56d370524c068c1d4d31cac653458a843d47f72  pty_linux_x64' | sha256sum -c -; \
    chmod 755 file_zip_linux_x64 7z_linux_x64 pty_linux_x64

FROM node:22-bookworm-slim AS web
WORKDIR /opt/mcsmanager/web
COPY --from=builder --chown=1000:1000 /bundle/web/ ./
COPY --from=builder /bundle/LICENSE /bundle/SKYSKI-COMPATIBILITY.md /opt/mcsmanager/
COPY dockerfile/skyski-start.cjs /opt/mcsmanager/start.cjs
RUN mkdir -p data logs && chown -R 1000:1000 data logs
USER 1000:1000
ENV MCSM_SKYSKI_SIDE=web
ENTRYPOINT ["node","/opt/mcsmanager/start.cjs"]
CMD ["app.js"]
EXPOSE 23333

FROM eclipse-temurin:21-jdk-noble AS daemon
COPY --from=web /usr/local/bin/node /usr/local/bin/node
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libstdc++6 procps curl unzip tar && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/mcsmanager/daemon
COPY --from=builder --chown=1000:1000 /bundle/daemon/ ./
COPY --from=builder /bundle/LICENSE /bundle/SKYSKI-COMPATIBILITY.md /opt/mcsmanager/
COPY dockerfile/skyski-start.cjs /opt/mcsmanager/start.cjs
RUN mkdir -p data logs && chown -R 1000:1000 data logs && node --version && java -version
USER 1000:1000
ENV MCSM_SKYSKI_SIDE=daemon MCSM_INSTANCES_BASE_PATH=/opt/mcsmanager/daemon/data/InstanceData
ENTRYPOINT ["node","/opt/mcsmanager/start.cjs"]
CMD ["app.js"]
EXPOSE 24444

# Single-container distribution for Docker management GUIs. Separate services above remain unchanged.
FROM node:22-bookworm-slim AS all-in-one
# The operator installs a compatible Linux JDK/JRE into the persistent /data/java directory.
RUN apt-get update && apt-get install -y --no-install-recommends tini ca-certificates libstdc++6 zlib1g libfontconfig1 libfreetype6 procps curl unzip tar gzip && rm -rf /var/lib/apt/lists/*
COPY --from=builder --chown=1000:1000 /bundle/daemon/ /opt/mcsmanager/daemon/
COPY --from=builder /bundle/LICENSE /bundle/SKYSKI-COMPATIBILITY.md /opt/mcsmanager/
WORKDIR /opt/mcsmanager
COPY --from=builder --chown=1000:1000 /bundle/web/ /opt/mcsmanager/web/
COPY dockerfile/skyski-all-in-one.cjs /opt/mcsmanager/all-in-one.cjs
RUN set -eu; \
    mkdir -p /data/web/data /data/web/logs /data/daemon/data /data/daemon/logs /data/java; \
    for side in web daemon; do \
      ln -s "/data/$side/data" "/opt/mcsmanager/$side/data"; \
      ln -s "/data/$side/logs" "/opt/mcsmanager/$side/logs"; \
    done; \
    chown -R 1000:1000 /data
USER 1000:1000
ENV MCSM_SKYSKI_SIDE=all-in-one HOME=/tmp MCSM_SKYSKI_NETWORK=bridge MCSM_INSTANCES_BASE_PATH=/opt/mcsmanager/daemon/data/InstanceData
ENV PATH=/data/java/default/bin:$PATH
VOLUME ["/data"]
EXPOSE 23333
STOPSIGNAL SIGTERM
ENTRYPOINT ["/usr/bin/tini","--","node","/opt/mcsmanager/all-in-one.cjs"]
CMD []
HEALTHCHECK --interval=15s --timeout=4s --start-period=45s CMD node -e 'const h=require("node:http");h.get("http://127.0.0.1:23333/api/auth/status",r=>{r.resume();process.exit([200,403].includes(r.statusCode)?0:1)}).on("error",()=>process.exit(1))'
