"""Runtime settings, read from Lambda environment variables."""
import os

PROCESSED_BUCKET = os.environ.get("PROCESSED_BUCKET", "")
GLUE_DATABASE = os.environ.get("GLUE_DATABASE", "bike_analytics")
GLUE_TABLE = os.environ.get("GLUE_TABLE", "daily_counts")
OUTPUT_PREFIX = os.environ.get("OUTPUT_PREFIX", "daily")
