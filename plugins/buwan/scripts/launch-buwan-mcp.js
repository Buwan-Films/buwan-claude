#!/usr/bin/env node
// Starts the Buwan MCP server (mcp/server.py) with the Python environment that /buwan:setup-kit created.
// stdout is the MCP channel: this script writes only to stderr.
const { spawn } = require("child_process");
const path = require("path");
const os = require("os");
const fs = require("fs");

const venv = process.env.BUWAN_VENV || path.join(os.homedir(), ".buwan", "venv");
const py = process.platform === "win32" ? path.join(venv, "Scripts", "python.exe") : path.join(venv, "bin", "python");
if (!fs.existsSync(py)) {
  process.stderr.write(`buwan MCP: Python environment not found at ${venv}. Run /buwan:setup-kit, then restart Claude Code.\n`);
  process.exit(3);
}
const child = spawn(py, [path.join(__dirname, "..", "mcp", "server.py")], {
  stdio: "inherit",
  env: { ...process.env, BUWAN_FCPXML_DTD: process.env.BUWAN_FCPXML_DTD || path.join(os.homedir(), ".buwan", "dtd", "FCPXMLv1_11.dtd") },
});
child.on("error", (err) => {
  process.stderr.write(`buwan MCP: could not start: ${err.message}\n`);
  process.exit(1);
});
child.on("exit", (code, signal) => {
  if (code === 1) process.stderr.write("buwan MCP: the server stopped. If it says \"No module named 'mcp'\", run /buwan:setup-kit again (it installs the new requirement).\n");
  process.exit(code ?? (signal ? 1 : 0));
});
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => child.kill(sig));
