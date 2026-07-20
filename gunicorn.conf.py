"""
gunicorn.conf.py
────────────────
Gunicorn configuration for Verse News production.
Reference: https://docs.gunicorn.org/en/stable/settings.html

Usage:
    gunicorn versenews.wsgi:application -c gunicorn.conf.py
"""
import multiprocessing
import os

# ── Binding ────────────────────────────────────────────────────────
bind    = os.getenv('GUNICORN_BIND',    '0.0.0.0:8000')
backlog = int(os.getenv('GUNICORN_BACKLOG', '2048'))

# ── Workers ────────────────────────────────────────────────────────
# Formula: (2 × CPU cores) + 1  is a safe starting point.
# Override with the GUNICORN_WORKERS env var.
workers     = int(os.getenv('GUNICORN_WORKERS', multiprocessing.cpu_count() * 2 + 1))
worker_class = os.getenv('GUNICORN_WORKER_CLASS', 'sync')
threads      = int(os.getenv('GUNICORN_THREADS', '1'))     # only used with gthread worker

# Use /dev/shm for worker heartbeat files (avoids disk I/O)
worker_tmp_dir = '/dev/shm'

# ── Timeouts ───────────────────────────────────────────────────────
timeout       = int(os.getenv('GUNICORN_TIMEOUT',    '120'))
graceful_timeout = int(os.getenv('GUNICORN_GRACEFUL_TIMEOUT', '30'))
keepalive     = int(os.getenv('GUNICORN_KEEPALIVE',  '5'))

# ── Worker recycling (prevents memory leaks) ───────────────────────
max_requests        = int(os.getenv('GUNICORN_MAX_REQUESTS',        '1000'))
max_requests_jitter = int(os.getenv('GUNICORN_MAX_REQUESTS_JITTER', '100'))

# ── Logging ────────────────────────────────────────────────────────
loglevel       = os.getenv('GUNICORN_LOG_LEVEL', 'info')
accesslog      = '-'     # stdout → captured by Docker / log aggregators
errorlog       = '-'     # stderr
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)sµs'

# ── Process naming ─────────────────────────────────────────────────
proc_name = 'versenews'

# ── Security ───────────────────────────────────────────────────────
limit_request_line   = 4096
limit_request_fields = 100

# ── Hooks ──────────────────────────────────────────────────────────
def on_starting(server):
    server.log.info("Verse News gunicorn starting — %d workers", workers)

def worker_exit(server, worker):
    server.log.info("Worker %s exiting (pid: %s)", worker, worker.pid)

def post_fork(server, worker):
    # Close any DB connections inherited from the master process
    from django.db import connections
    for conn in connections.all():
        conn.close()
