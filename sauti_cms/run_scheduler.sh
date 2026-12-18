#!/bin/sh
# Scheduler script to publish scheduled posts and videos
# Runs every minute to check for due content

while true; do
    echo "[$(date)] Running scheduled content publisher..."
    python manage.py publish_scheduled
    # Keeps the public statistics ready so visitors never wait for the helpline.
    python manage.py refresh_helpline_stats
    # Retries reports the helpline could not take when they were submitted.
    python manage.py send_reports_to_helpline
    echo "[$(date)] Sleeping for 60 seconds..."
    sleep 60
done
