FROM alpine:3.20 AS downloader

RUN apk add --no-cache wget && \
    wget -q -O /tmp/hadoop-aws-3.3.6.jar \
      https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.6/hadoop-aws-3.3.6.jar && \
    wget -q -O /tmp/aws-java-sdk-bundle-1.12.367.jar \
      https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.367/aws-java-sdk-bundle-1.12.367.jar

FROM apache/hive:4.0.0

COPY --from=downloader /tmp/hadoop-aws-3.3.6.jar /opt/hive/lib/
COPY --from=downloader /tmp/aws-java-sdk-bundle-1.12.367.jar /opt/hive/lib/
