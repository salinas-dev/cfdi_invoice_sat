FROM odoo:17

USER root
RUN pip3 install --no-cache-dir --break-system-packages \
    xlsxwriter>=3.1.0 \
    requests>=2.31.0 \
    || pip3 install --no-cache-dir xlsxwriter requests

USER odoo
