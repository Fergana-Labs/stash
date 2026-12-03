"""Register the PDF slide deck exporter."""

from ..integrations.registry import register_exporter

register_exporter("pdf", "backend.exports.pdf.export_pdf")
