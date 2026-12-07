from sqlalchemy import inspect

from backend.reports import pdf_generator


def test_pdf_generation_initializes_missing_database_and_handles_empty_articles(
    isolated_database, tmp_path
):
    output_dir = tmp_path / "pdfs"
    assert not isolated_database.DATABASE_PATH.exists()

    report_path = pdf_generator.generate_pdf_report(output_dir)

    assert isolated_database.DATABASE_PATH.exists()
    assert "articles" in inspect(isolated_database.engine).get_table_names()
    assert report_path.is_file()
    assert report_path.stat().st_size > 0
    assert b"Aucun article n'est disponible" in report_path.read_bytes()


def test_pdf_contains_articles_and_successive_reports_are_unique(
    isolated_database, tmp_path
):
    isolated_database.initialize_database()
    isolated_database.save_articles(
        [
            {
                "title": "PDF sample title",
                "link": "https://articles.invalid/pdf",
                "source": "PDF sample source",
                "published": "2026-12-01",
                "content": "PDF sample content",
            }
        ]
    )
    output_dir = tmp_path / "pdfs"

    first_report = pdf_generator.generate_pdf_report(output_dir)
    second_report = pdf_generator.generate_pdf_report(output_dir)
    pdf_content = first_report.read_bytes()

    assert first_report != second_report
    assert first_report.is_file() and second_report.is_file()
    assert b"PDF sample title" in pdf_content
    assert b"PDF sample source" in pdf_content
    assert b"PDF sample content" in pdf_content
