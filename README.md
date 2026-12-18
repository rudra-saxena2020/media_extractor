# MediaExtract v2
Install Python 3.10+, FFmpeg on PATH, and dependencies: `python -m pip install -r requirements.txt`. Run `python app.py` and open http://127.0.0.1:8000. Keep yt-dlp updated; some YouTube formats require a supported JavaScript runtime and additional yt-dlp components.

Claude Desktop: add the following to its MCP configuration (replace absolute paths with your actual Python executable and script path), then restart Claude Desktop. Keep app.py running.

```json
{"mcpServers":{"mediaextract":{"command":"/absolute/path/to/python","args":["/absolute/path/to/mediaextract/mcp_server.py"],"env":{"MEDIA_URL":"http://127.0.0.1:8000","MEDIA_OUTPUT":"/absolute/path/to/saved"}}}}
```
Ask Claude to call extract_batch with authorized URLs, poll media_status, then call save_batch. The ZIP is saved on the computer running MCP, not automatically on a remote user's phone.

Local development only. Do not expose the Flask development server publicly. For remote access use a production server, HTTPS, authentication, isolated workers with restricted network access, quotas, storage cleanup and persistent job storage. MEDIA_TOKEN optionally requires a bearer token on all HTTP requests (the browser UI does not currently support token entry). Jobs are in memory; files persist until manually removed from downloads. Only download authorized content consistent with platform rules. No private/DRM bypass. Live platform downloads and Claude integration have not been verified.
