FROM python:3.12-slim
WORKDIR /app
COPY runway.py alerts.py template.html demo.json LICENSE ./
ENV PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
ENTRYPOINT ["python", "/app/runway.py"]
CMD ["--json"]
