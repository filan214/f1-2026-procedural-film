"""Start the installed add-on in a dedicated factory-startup Blender window."""
import json
import os
from pathlib import Path

import bpy
import addon_utils

root = Path(__file__).resolve().parents[1]
addon = addon_utils.enable("blender_mcp", default_set=False, persistent=False)
if addon is None:
    raise RuntimeError("Enable the installed MCP for Blender add-on for this Blender version.")
bpy.context.scene.blendermcp_auto_start_server = False
server = addon.BlenderMCPServer(host="127.0.0.1", port=0)
server.start()
if not server.running:
    raise RuntimeError("The project Blender MCP listener did not start.")
bpy.types.BlenderMCPServer_instance = server
(root / "board/mcp-session.json").write_text(json.dumps({
    "host": "127.0.0.1", "port": server.socket.getsockname()[1], "pid": os.getpid(),
    "addon": addon.bl_info["version"], "blender": bpy.app.version_string
}, indent=2))
