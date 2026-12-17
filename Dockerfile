FROM python:3.13.18-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    XDG_CONFIG_HOME=/config \
    TERM=xterm-256color \
    COLORTERM=truecolor

# /config gehört dem App-User, damit ein neues Volume dort beschreibbar ist
RUN useradd --create-home --uid 1000 app \
    && mkdir /config \
    && chown app:app /config

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY explore.py explore_tui.py hisinone_noten.py leistungen.py list_links.py login_test.py ./
COPY hisinone ./hisinone

USER app
VOLUME /config

# Das Skript ist austauschbar: docker run ... <image> leistungen.py
ENTRYPOINT ["python"]
CMD ["explore_tui.py"]
