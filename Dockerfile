FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src
COPY knowledge ./knowledge
COPY README.md constraints.txt ./

# constraints.txt pins the upstream versions this template was last tested with.
# uv provides `uvx`, which the MCP example uses to start its server.
RUN pip install --no-cache-dir hatchling uv \
    && pip install --no-cache-dir -c constraints.txt -e ".[dev]"

COPY . .

ENV PYTHONPATH=/app/src:$PYTHONPATH
ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "strands_template.main"]
