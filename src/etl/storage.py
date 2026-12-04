"""All S3 / Glue I/O for the ETL, kept separate from the transform logic.

awswrangler comes from the AWS-managed AWSSDKPandas Lambda layer.
"""
import awswrangler as wr
import pandas as pd

import config


def read_raw_csv(bucket: str, key: str) -> pd.DataFrame:
    return wr.s3.read_csv(f"s3://{bucket}/{key}")


def write_daily(daily: pd.DataFrame) -> None:
    """Write partitioned Parquet and register/update the Glue table.

    overwrite_partitions makes reruns idempotent: uploading the same file
    twice replaces each year's data and never duplicates it.
    """
    wr.s3.to_parquet(
        df=daily,
        path=f"s3://{config.PROCESSED_BUCKET}/{config.OUTPUT_PREFIX}/",
        dataset=True,
        partition_cols=["year"],
        mode="overwrite_partitions",
        database=config.GLUE_DATABASE,
        table=config.GLUE_TABLE,
    )
