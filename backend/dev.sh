#!/bin/bash
# Start backend in development mode with auto-reload.
# uvicorn[standard] includes watchfiles which handles the file watching.
uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --reload \
  --reload-dir app \
  --log-level info
