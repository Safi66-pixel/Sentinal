from __future__ import annotations

from pathlib import Path
import shutil
import time

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType, TimestampType


SYSTEM_METRIC_SCHEMA = StructType([
    StructField("event_id", StringType(), False),
    StructField("event_type", StringType(), False),
    StructField("schema_version", StringType(), False),
    StructField("timestamp", TimestampType(), False),
    StructField("host_id", StringType(), False),
    StructField("cpu_percent", DoubleType(), True),
])


def create_spark_session(app_name: str = "sentinel-batch") -> SparkSession:
    return (SparkSession.builder.master("local[2]")
            .appName(app_name)
            .config("spark.ui.enabled", "false")
            .config("spark.driver.memory", "512m")
            .config("spark.sql.shuffle.partitions", "2")
            .config("spark.sql.parquet.compression.codec", "snappy")
            .getOrCreate())


def process_json_lines(spark: SparkSession, input_path: str, output_path: str, window_seconds: int = 60) -> dict[str, object]:
    started = time.monotonic()
    frame = spark.read.option("mode", "PERMISSIVE").json(input_path, schema=SYSTEM_METRIC_SCHEMA)
    valid = frame.filter(F.col("event_id").isNotNull() & F.col("event_type").eqNullSafe("system-metrics"))
    valid = valid.dropDuplicates(["event_id"])

    windowed = (valid.withColumn("window_start", F.window(F.col("timestamp"), f"{window_seconds} seconds").start)
                .groupBy("window_start", "host_id")
                .agg(F.avg("cpu_percent").alias("cpu_mean"), F.count("event_id").alias("events"))
                .orderBy("window_start", "host_id"))

    destination = Path(output_path)
    if destination.exists():
        shutil.rmtree(destination)
    windowed.write.mode("overwrite").parquet(str(destination))
    elapsed = max(time.monotonic() - started, 1e-9)
    written = windowed.count()
    return {"records_written": written, "elapsed_seconds": elapsed, "throughput_records_per_second": written / elapsed}
