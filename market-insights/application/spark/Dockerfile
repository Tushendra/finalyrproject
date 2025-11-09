# === Base Image ===
FROM python:3.11-bookworm

# === Install dependencies ===
RUN apt-get update && apt-get install -y \
        openjdk-17-jdk \
        wget \
        curl \
        unzip \
    && rm -rf /var/lib/apt/lists/*

# === Set environment variables for Java and Spark ===
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH=$JAVA_HOME/bin:$PATH

# === Install Spark 4.1.0-preview2 (prebuilt) ===
ENV SPARK_VERSION=4.1.0-preview2
ENV SPARK_HOME=/opt/spark
RUN wget https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop3.tgz \
    && tar -xzf spark-${SPARK_VERSION}-bin-hadoop3.tgz -C /opt/ \
    && mv /opt/spark-${SPARK_VERSION}-bin-hadoop3 $SPARK_HOME \
    && rm spark-${SPARK_VERSION}-bin-hadoop3.tgz

ENV PATH=$SPARK_HOME/bin:$PATH

# === Pre-download Hadoop Azure + Jackson JARs for ADLS Gen2 ===
RUN mkdir -p $SPARK_HOME/jars \
    && curl -L -o $SPARK_HOME/jars/hadoop-azure-3.3.4.jar https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-azure/3.3.4/hadoop-azure-3.3.4.jar \
    && curl -L -o $SPARK_HOME/jars/hadoop-azure-bfs-3.3.4.jar https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-azure-bfs/3.3.4/hadoop-azure-bfs-3.3.4.jar \
    && curl -L -o $SPARK_HOME/jars/hadoop-azure-datalake-3.3.4.jar https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-azure-datalake/3.3.4/hadoop-azure-datalake-3.3.4.jar \
    && curl -L -o $SPARK_HOME/jars/hadoop-common-3.3.4.jar https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-common/3.3.4/hadoop-common-3.3.4.jar \
    && curl -L -o $SPARK_HOME/jars/jackson-core-asl-1.9.13.jar https://repo1.maven.org/maven2/org/codehaus/jackson/jackson-core-asl/1.9.13/jackson-core-asl-1.9.13.jar \
    && curl -L -o $SPARK_HOME/jars/jackson-mapper-asl-1.9.13.jar https://repo1.maven.org/maven2/org/codehaus/jackson/jackson-mapper-asl/1.9.13/jackson-mapper-asl-1.9.13.jar

# === Set working directory ===
WORKDIR /opt/spark/work-dir

# === Install Python libraries for Spark app ===
RUN pip install --no-cache-dir azure-storage-blob pandas scikit-learn pyspark

# === Copy Spark application script ===
COPY process-data.py /opt/spark/work-dir/

# === Default entrypoint ===
ENTRYPOINT ["spark-submit", "--packages", "com.microsoft.azure:azure-storage:7.0.1", "/opt/spark/work-dir/process-data.py"]
