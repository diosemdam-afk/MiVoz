FROM python:3.12-slim
WORKDIR /app
COPY server.py /app/server.py
RUN useradd --system --no-create-home mivoz
USER mivoz
EXPOSE 8080
CMD ["python", "-B", "server.py"]
