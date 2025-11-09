from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, avg, trim, regexp_replace
from pyspark.ml.feature import VectorAssembler, StringIndexer
from pyspark.ml.regression import LinearRegression
from pyspark.sql.types import StructType, StructField, StringType, DoubleType
import os, re, traceback
from datetime import datetime

# ==========================
# Step 0: Initialize Spark with Azure Connection String
# ==========================
# Normally, you'd get this from an environment variable:
# conn_str = os.environ["AZURE_STORAGE_CONNECTION_STRING"]

conn_str = "DefaultEndpointsProtocol=https;AccountName=fystaccountbits;AccountKey=O2I6pYTdP787u7KlimmJ5a6Czs8Q61RJn95xU4531aCcLXWFTsVGpH1/w0k0HincEcI2hT8Hd9+q+ASt/DzRMw==;EndpointSuffix=core.windows.net"

# Extract AccountName and AccountKey from connection string
match_key = re.search(r"AccountKey=([^;]+)", conn_str)
match_name = re.search(r"AccountName=([^;]+)", conn_str)

if not (match_key and match_name):
    raise Exception("❌ Invalid Azure connection string: AccountName or AccountKey missing")

storage_account_key = match_key.group(1)
storage_account_name = match_name.group(1)

spark = SparkSession.builder.appName("CallCentreCSATAnalytics").getOrCreate()

# ✅ Configure ADLS Gen2 access
hconf = spark.sparkContext._jsc.hadoopConfiguration()
hconf.set(f"fs.azure.account.key.{storage_account_name}.dfs.core.windows.net", storage_account_key)
hconf.set(f"fs.azure.account.auth.type.{storage_account_name}.dfs.core.windows.net", "SharedKey")
hconf.set("fs.azure.createRemoteFileSystemDuringInitialization", "false")
hconf.set("fs.azure", "org.apache.hadoop.fs.azure.NativeAzureFileSystem")
hconf.set("fs.abfss.impl", "org.apache.hadoop.fs.azurebfs.SecureAzureBlobFileSystem")
hconf.set("fs.AbstractFileSystem.abfss.impl", "org.apache.hadoop.fs.azurebfs.Abfs")

spark.sparkContext.setLogLevel("ERROR")
print("✅ Spark session started with connection string authentication")

# ==========================
# Step 1: Load Data
# ==========================
input_path = f"abfss://bitsprojectfy@{storage_account_name}.dfs.core.windows.net/raw/callcentre_sentiment_data.csv"

data_schema = StructType([
    StructField("ID", StringType(), True),
    StructField("Customer Name", StringType(), True),
    StructField("Sentiment", StringType(), True),
    StructField("CSAT Score", StringType(), True),
    StructField("Call Timestamp", StringType(), True),
    StructField("Reason", StringType(), True),
    StructField("City", StringType(), True),
    StructField("State", StringType(), True),
    StructField("Channel", StringType(), True),
    StructField("Response Time", StringType(), True),
    StructField("Call Duration (Minutes)", StringType(), True),
    StructField("Call Center", StringType(), True)
])

df = spark.read.option("header", True).schema(data_schema).csv(input_path)
df = df.cache()

initial_count = df.count()
print(f"✅ Data loaded successfully. Initial row count: {initial_count}")
if initial_count == 0:
    print("\n\n--- 🛑 CRITICAL LOAD FAILURE 🛑 ---")
    spark.stop()
    exit()

df.printSchema()

# ==========================
# Step 2: Cleaning & Feature Engineering
# ==========================
df = df.withColumnRenamed("CSAT Score", "CSAT_Score") \
       .withColumnRenamed("Call Duration (Minutes)", "Call_Duration_Minutes") \
       .withColumnRenamed("Response Time", "Response_Time")

df = df.withColumn("SLA_Compliance", when(col("Response_Time").contains("Within SLA"), 1).otherwise(0))

categorical_cols = ["Sentiment", "Channel", "Call Center"]
for col_name in categorical_cols:
    indexer = StringIndexer(inputCol=col_name, outputCol=f"{col_name.replace(' ', '')}_Index", handleInvalid="keep")
    df = indexer.fit(df).transform(df)

df = df.withColumn("CSAT_Score", regexp_replace(trim(col("CSAT_Score")), "[^0-9.]", "").cast("double"))
df = df.withColumn("Call_Duration_Minutes", regexp_replace(trim(col("Call_Duration_Minutes")), "[^0-9.]", "").cast("double"))
df = df.withColumn("SLA_Compliance", col("SLA_Compliance").cast("double"))

df_clean = df.dropna(subset=["CSAT_Score"]).cache()

mean_duration = df_clean.select(avg("Call_Duration_Minutes")).first()[0] or 0.0
mean_sla = df_clean.select(avg("SLA_Compliance")).first()[0] or 0.0

df_clean = df_clean.fillna({
    "Call_Duration_Minutes": mean_duration,
    "SLA_Compliance": mean_sla
}).cache()

print(f"✅ Data cleaning complete. Final row count: {df_clean.count()}")

# ==========================
# Step 3: Feature Assembly for ML
# ==========================
feature_cols = [
    "Call_Duration_Minutes", "SLA_Compliance",
    "Sentiment_Index", "Channel_Index", "CallCenter_Index"
]

assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
df_features = assembler.transform(df_clean)

print("✅ Feature assembly done")
df_features.select("CSAT_Score", "features").show(5, truncate=False)

# ==========================
# Step 4: Train Linear Regression Model
# ==========================
lr = LinearRegression(labelCol="CSAT_Score", featuresCol="features")
lr_model = lr.fit(df_features)

print("✅ Model training complete")
print(f"Coefficients: {lr_model.coefficients}")
print(f"Intercept: {lr_model.intercept}")
print(f"R-squared: {lr_model.summary.r2}")

# ==========================
# 🧪 Step 4.5: Explicit ADLS Write Test
# ==========================
print("🧪 Testing ADLS write access (explicit check)...")
try:
    test_df = spark.createDataFrame([(1, "ADLS write OK", datetime.now().isoformat())], ["id", "note", "timestamp"])
    test_path = f"abfss://bitsprojectfy@{storage_account_name}.dfs.core.windows.net/processed/test_write_explicit"
    test_df.write.mode("overwrite").option("header", True).csv(test_path)
    print(f"✅ Test write succeeded at: {test_path}")
except Exception as e:
    print("🛑 Test write failed! Full traceback below:")
    traceback.print_exc()

# ==========================
# Step 5: Save Model to ADLS Gen2
# ==========================
model_output_path = f"abfss://bitsprojectfy@{storage_account_name}.dfs.core.windows.net/processed/models/csat_linear_model"

try:
    lr_model.save(model_output_path)
    print(f"✅ Model saved successfully at: {model_output_path}")
except Exception as e:
    print("🛑 Model save failed! Full traceback below:")
    traceback.print_exc()

# ==========================
# Step 6: Save Predictions to ADLS
# ==========================
predictions = lr_model.transform(df_features)
predictions.select("CSAT_Score", "prediction").show(10, truncate=False)

output_predictions_path = f"abfss://bitsprojectfy@{storage_account_name}.dfs.core.windows.net/processed/predictions/csat_predictions"
try:
    predictions.select("ID", "Customer Name", "CSAT_Score", "prediction") \
        .write.mode("overwrite").option("header", True).csv(output_predictions_path)
    print(f"✅ Predictions saved successfully at: {output_predictions_path}")
except Exception as e:
    print("🛑 Predictions save failed! Full traceback below:")
    traceback.print_exc()

# ==========================
# Step 7: Stop Spark
# ==========================
spark.stop()
print("✅ Spark session stopped")
