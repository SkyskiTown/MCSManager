# Skyski Console compatibility

This development branch is based on official MCSManager v10.22.2 (Panel 10.22.2, Daemon 4.19.4), upstream commit `da1cb82382750bbceed0783e54269cdf994042a6`.

The Console gateway, frontend terminal authentication, and managed file-transfer adapters are maintained directly in the native panel, frontend and daemon sources. Upstream license and notices are retained. No private Console application code, credentials, or deployment configuration is included. Managed gateway and file-transfer capabilities require explicit runtime configuration and network isolation.

The official master branch is not modified. Console integration acceptance must use the exact adapted commit before a production upgrade. No release is published by this development change.
