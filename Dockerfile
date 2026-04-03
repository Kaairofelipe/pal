FROM agnohq/python:3.12

# ---------------------------------------------------------------------------
# System dependencies
# ---------------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
        git \
        git-lfs \
        openssh-client \
    && rm -rf /var/lib/apt/lists/*

# Git defaults for agent use
RUN git config --system init.defaultBranch main \
    && git config --system user.name "Pal" \
    && git config --system user.email "pal@agno.com" \
    && git config --system advice.detachedHead false \
    && git config --system --add safe.directory '*'

# Credential helper — stores GITHUB_ACCESS_TOKEN in memory, never on disk
RUN printf '%s\n' \
        '#!/bin/bash' \
        'if [ -n "$GITHUB_ACCESS_TOKEN" ]; then' \
        '    echo "protocol=https"' \
        '    echo "host=github.com"' \
        '    echo "username=x-access-token"' \
        '    echo "password=$GITHUB_ACCESS_TOKEN"' \
        'fi' \
        > /usr/local/bin/git-credential-pal \
    && chmod +x /usr/local/bin/git-credential-pal \
    && git config --system credential.helper '/usr/local/bin/git-credential-pal'

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# ---------------------------------------------------------------------------
# Create non-root user
# ---------------------------------------------------------------------------
RUN groupadd -g 61000 app \
    && useradd -g 61000 -u 61000 -ms /bin/bash app

# ---------------------------------------------------------------------------
# Application code
# ---------------------------------------------------------------------------
WORKDIR /app

COPY requirements.txt ./
RUN uv pip sync requirements.txt --system

COPY --chown=app:app . .

# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
RUN chmod +x /app/scripts/entrypoint.sh

USER app

EXPOSE 8000

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
CMD ["chill"]
