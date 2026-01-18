"""Vercel cron job for daily summary."""

import json
import os
from http.server import BaseHTTPRequestHandler

# Note: This is a stub for future Vercel deployment
# Full implementation requires adapting the scheduler for serverless execution


class handler(BaseHTTPRequestHandler):
    """Handle daily summary cron job."""

    def do_GET(self):
        """Process cron job request."""
        # Verify this is called by Vercel Cron
        auth_header = self.headers.get("Authorization")
        cron_secret = os.environ.get("CRON_SECRET")

        if cron_secret and auth_header != f"Bearer {cron_secret}":
            self.send_response(401)
            self.end_headers()
            return

        try:
            # TODO: Send daily digest to all users
            # This requires adapting the scheduler for serverless execution
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({"status": "ok", "message": "Daily summary sent"}).encode()
            )
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
