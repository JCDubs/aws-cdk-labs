// The setup screen's only window into the app: a few named calls, no Node.
"use strict";

const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("labs", {
  state: () => ipcRenderer.invoke("labs:state"),
  setup: (choice) => ipcRenderer.invoke("labs:setup", choice),
  openDataFolder: () => ipcRenderer.invoke("labs:open-data"),
  onStatus: (callback) =>
    ipcRenderer.on("labs:status", (_event, id, status) => callback(id, status)),
  onLog: (callback) =>
    ipcRenderer.on("labs:log", (_event, text) => callback(text)),
});
