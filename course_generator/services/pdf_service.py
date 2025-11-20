from django.template.loader import render_to_string
import tempfile
import logging

logger = logging.getLogger(__name__)

class PDFService:
    def generate_course_pdf(self, course, template_name='course_generator/pdf_template.html'):
        try:
            from weasyprint import HTML
            html_string = render_to_string(template_name, {'course': course})
            with tempfile.NamedTemporaryFile(delete=True) as output:
                HTML(string=html_string).write_pdf(output.name)
                output.seek(0)
                return output.read()
        except (ImportError, OSError) as e:
            logger.warning(f"WeasyPrint failed ({e}), falling back to xhtml2pdf.")
            try:
                from xhtml2pdf import pisa
                from io import BytesIO
                
                html_string = render_to_string(template_name, {'course': course})
                result = BytesIO()
                pdf = pisa.pisaDocument(BytesIO(html_string.encode("UTF-8")), result)
                
                if not pdf.err:
                    return result.getvalue()
                else:
                    logger.error("xhtml2pdf generation failed.")
                    return b"Error generating PDF."
            except ImportError:
                logger.error("Neither WeasyPrint nor xhtml2pdf are available.")
                return b"PDF generation unavailable. Please install GTK3 for WeasyPrint or xhtml2pdf."
