"""Lambda entry point: triggered when a CSV lands in the raw bucket."""
import json
import urllib.parse

import storage
import transform


def lambda_handler(event, context):
    results = []
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        raw = storage.read_raw_csv(bucket, key)
        daily, stats = transform.run(raw)
        storage.write_daily(daily)

        stats["source"] = f"s3://{bucket}/{key}"
        # One JSON line per run, so CloudWatch Logs Insights can query it.
        print(json.dumps({"event": "etl_complete", **stats}))
        results.append(stats)
    return {"processed": results}
