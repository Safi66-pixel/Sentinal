from __future__ import annotations

import time
from pyspark.sql import SparkSession, functions as F


def create_streaming_session(app_name: str = "sentinel-streaming") -> SparkSession:
    return (SparkSession.builder.master("local[2]").appName(app_name)
            .config("spark.ui.enabled", "false")
            .config("spark.driver.memory", "512m")
            .config("spark.sql.shuffle.partitions", "2")
            .config("spark.streaming.stopGracefullyOnShutdown", "true")
            .getOrCreate())


def build_stream(spark: SparkSession, bootstrap_servers: str = "localhost:9092", topic: str = "system-metrics"):
    raw = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", bootstrap_servers)
           .option("subscribe", topic)
           .option("startingOffsets", "earliest")
           .option("failOnDataLoss", "false")
           .load())
    parsed = (raw.select(F.from_json(F.decode(F.col("value"), "UTF-8"), "event_id STRING, event_type STRING, schema_version STRING, timestamp STRING, host_id STRING, cpu_percent DOUBLE").alias("e"), F.col("timestamp").alias("kafka_timestamp"), F.col("partition"), F.col("offset"))
              .select("e.*", "kafka_timestamp", "partition", "offset")
              .withColumn("timestamp", F.to_timestamp("timestamp"))
              .withColumn("_kafka_lag_check", F.col("kafka_timestamp")))
    return parsed.filter(F.col("event_id").isNotNull() & F.col("event_type").eqNullSafe("system-metrics")).dropDuplicates(["event_id"])


def start_windowed_query(stream, output_path: str, checkpoint_path: str, window_seconds: int = 60, trigger_seconds: int = 5):
    windowed = (stream.withColumn("window", F.window("timestamp", f"{window_seconds} seconds"))
                .groupBy("window", "host_id")
                .agg(F.avg("cpu_percent").alias("cpu_mean"), F.count("event_id").alias("events")))
    return (windowed.writeStream.format("parquet").outputMode("append")
            .option("path", output_path).option("checkpointLocation", checkpoint_path)
            .trigger(processingTime=f"{trigger_seconds} seconds")
            .start())
