from backend.database.catalog import get_catalog
from backend.database.analysis_store import save_analysis
from backend.reports import pdf_generator


def assert_pdf_is_complete(report_path):
    pdf_content = report_path.read_bytes()

    assert pdf_content.startswith(b"%PDF-")
    assert pdf_content.rstrip().endswith(b"%%EOF")


def test_pdf_generation_handles_empty_selected_articles_without_database_access(
    isolated_database, tmp_path
):
    output_dir = tmp_path / "pdfs"
    assert not isolated_database.DATABASE_PATH.exists()

    report_path = pdf_generator.generate_pdf_report([], output_dir)

    assert not isolated_database.DATABASE_PATH.exists()
    assert report_path.is_file()
    assert report_path.stat().st_size > 0
    pdf_content = report_path.read_bytes()
    assert_pdf_is_complete(report_path)
    assert b"Aucun article n'est disponible" in pdf_content
    assert b"Page 1" in pdf_content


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

    selected_articles = get_catalog()["articles"]
    first_report = pdf_generator.generate_pdf_report(selected_articles, output_dir)
    second_report = pdf_generator.generate_pdf_report(selected_articles, output_dir)
    pdf_content = first_report.read_bytes()

    assert first_report != second_report
    assert first_report.is_file() and second_report.is_file()
    assert_pdf_is_complete(first_report)
    assert b"PDF sample title" in pdf_content
    assert b"PDF sample source" in pdf_content
    assert b"PDF sample content" in pdf_content
    assert b"Lire l'article" in pdf_content
    assert b"https://articles.invalid/pdf" in pdf_content


def test_pdf_uses_stored_summaries_and_falls_back_to_raw_content(
    isolated_database, tmp_path
):
    isolated_database.initialize_database()
    isolated_database.save_articles(
        [
            {
                "title": "Article résumé",
                "link": "https://articles.invalid/summary",
                "source": "Source du résumé",
                "published": "2026-12-01",
                "content": "Raw content should be replaced by its stored summary.",
            },
            {
                "title": "Article sans analyse",
                "link": "https://articles.invalid/fallback",
                "source": "Source sans analyse",
                "published": "2026-12-02",
                "content": "Raw content is used when no summary exists.",
            },
        ]
    )
    articles = isolated_database.get_articles()
    save_analysis(
        articles[0].id,
        {
            "summary": "Résumé français : sécurité, données, cœur et éclairage.",
            "category": "Technologie",
            "keywords": ["sécurité"],
            "score": 85,
            "score_details": {},
        },
    )

    report_path = pdf_generator.generate_pdf_report(
        get_catalog()["articles"], tmp_path / "pdfs"
    )
    pdf_content = report_path.read_bytes()

    assert_pdf_is_complete(report_path)
    assert b"Article r" in pdf_content
    assert b"R\\351sum\\351 fran\\347ais" in pdf_content
    assert b"s\\351curit\\351, donn\\351es, c\\234ur" in pdf_content
    assert b"\\351clairage." in pdf_content
    assert b"Raw content should be replaced by its stored summary." not in pdf_content
    assert b"Raw content is used when no summary exists." in pdf_content
    assert b"Page 1" in pdf_content


def test_pdf_renders_articles_with_missing_optional_fields(isolated_database, tmp_path):
    isolated_database.initialize_database()
    isolated_database.save_articles(
        [
            {
                "title": None,
                "link": "https://articles.invalid/missing-fields",
                "source": None,
                "published": None,
                "content": None,
            }
        ]
    )

    report_path = pdf_generator.generate_pdf_report(
        get_catalog()["articles"], tmp_path / "pdfs"
    )
    pdf_content = report_path.read_bytes()

    assert_pdf_is_complete(report_path)
    assert b"Sans titre" in pdf_content
    assert b"Inconnue" in pdf_content
    assert b"Non renseign" in pdf_content
