# Serving the frontend

The frontend is a standalone static app — serve it with any static file server,
separate from the backend (which runs on `:8000`).

```bash
cd frontend
python3 -m http.server 5500
```

Then open <http://localhost:5500/>.

By default it talks to the backend at `http://localhost:8000`. To point at a
different backend, pass it in the URL:

```
http://localhost:5500/?api=http://localhost:8123
```

The backend enables CORS (`allow_origins=["*"]` by default), so the page can call
the API and open the SSE stream cross-origin.
