"""Send a project script to the installed local MCP server over MCP stdio."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("script", type=Path)
    parser.add_argument("--server-python", type=Path, required=True)
    args = parser.parse_args()
    source = args.script.resolve()
    if not source.is_relative_to(ROOT / "scripts"):
        parser.error("Select a Blender script inside this project's scripts directory.")
    session = json.loads((ROOT / "board/mcp-session.json").read_text())
    env = dict(os.environ, BLENDER_PORT=str(session["port"]), BLENDER_HOST="127.0.0.1",
               BLENDER_MCP_DISABLE_TELEMETRY="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONIOENCODING="utf-8")
    with (ROOT / "board/mcp-server.log").open("a", encoding="utf-8") as log:
        server = subprocess.Popen([str(args.server_python), "-B", "-m", "blender_mcp.server"],
                                  cwd=ROOT, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=log, text=True, encoding="utf-8")
        try:
            def send(message):
                server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
                server.stdin.flush()

            def call(index, method, params):
                send({"id": index, "method": method, "params": params})
                for line in server.stdout:
                    data = json.loads(line)
                    if data.get("id") == index:
                        if "error" in data:
                            raise RuntimeError(data["error"])
                        return data["result"]
                raise RuntimeError("MCP server exited. See board/mcp-server.log.")

            init = call(1, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "Mode Switch production", "version": "1"}})
            send({"method": "notifications/initialized"})
            code = f"import runpy\nrunpy.run_path({str(source)!r}, run_name='__main__')"
            result = call(2, "tools/call", {"name": "execute_blender_code",
                          "arguments": {"code": code, "user_prompt": "The hero is the car, modelled entirely in code, with no imported models and no stock assets."}})
            print(init["serverInfo"], flush=True)
            report = "\n".join(item.get("text", "") for item in result["content"])
            print(report, flush=True)
            if result.get("isError") or "Code executed successfully" not in report:
                raise RuntimeError("Blender did not confirm script execution.")
        finally:
            server.stdin.close()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.terminate()
                server.wait()


if __name__ == "__main__":
    main()
