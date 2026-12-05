import http from "http";
import { Server, Socket } from "socket.io";
import { logger } from "./log";
import { authorizeSocket, bindManagedSocket } from "./skyski_socket";
import { TerminalBridge } from "./terminal_bridge";
import { systemConfig } from "../setting";

export default class SocketService {
  public static server: Server;
  public static readonly socketsMap = new Map<string, Socket>();

  public static setUpSocketIO(httpServer: http.Server) {
    const io = new Server(httpServer, {
      path: "/socket.io",
      transports: process.env.SKYSKI_MCSM_GATEWAY_KEY && process.env.SKYSKI_MCSM_SOCKET_ENABLED === "1" ? ["websocket"] : ["polling", "websocket"],
      allowRequest: (req, callback) => { authorizeSocket(req).then(ok => callback(null, ok), () => callback(null, false)); },
      cors: {
        // temporary
        origin: "*",
        methods: ["GET", "POST"],
        credentials: true
      },
      maxHttpBufferSize: 1e7
    });

    io.on("connection", (socket) => {
      // When the user is connected to the Websocket, join the global and bind related events
      logger.info(`Websocket ${socket.id}(${socket.handshake.address}) connection`);
      this.socketsMap.set(socket.id, socket);
      // Bind the terminal bridge so terminal IO works in proxy mode.
      // Harmless in direct mode: no browser connects to /socket.io in direct
      // mode (the panel returns the daemon addr), and a stray browser would
      // be rejected by verifyProxyToken (no valid token).
      if (process.env.SKYSKI_MCSM_GATEWAY_KEY) bindManagedSocket(socket);
      else TerminalBridge.bindBrowserConnection(socket);
      // When the user Websocket is disconnected, delete from the Socket list and release some resources
      socket.on("disconnect", () => {
        this.socketsMap.delete(socket.id);
        for (const name of socket.eventNames()) socket.removeAllListeners(name);
        logger.info(`Websocket ${socket.id}(${socket.handshake.address}) disconnected`);
      });
    });

    this.server = io;
    return this.server;
  }
}
