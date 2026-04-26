FROM python:3.11-slim
WORKDIR /app
COPY chat chat/
RUN pip install rich
CMD ["python", "-m", "chat.main"]
