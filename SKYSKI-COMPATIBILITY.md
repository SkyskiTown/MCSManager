# Skyski Console compatibility

This development branch is based on official MCSManager v10.22.2 (Panel 10.22.2, Daemon 4.19.4), upstream commit `da1cb82382750bbceed0783e54269cdf994042a6`.

The Console gateway, frontend terminal authentication, and managed file-transfer adapters are maintained directly in the native panel, frontend and daemon sources. Upstream license and notices are retained. No private Console application code, credentials, or deployment configuration is included. Managed gateway and file-transfer capabilities require explicit runtime configuration and network isolation.

The official master branch is not modified. Console integration acceptance must use the exact adapted commit before a production upgrade. No release is published by this development change.

Standalone mode retains the upstream instance-detail denial error contract (HTTP 500 for the existing handler-thrown permission error). Console-managed mode explicitly returns HTTP 403 for the same denied request; neither mode grants access. The original upstream integration assertions remain unchanged. Run the full upstream Test MCSManager workflow on develop as well as master before promoting changes.
