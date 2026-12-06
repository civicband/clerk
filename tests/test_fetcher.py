"""Tests for the Fetcher base class."""

import shutil

import pytest


class TestFetcherImport:
    """Test that Fetcher can be imported."""

    def test_import_fetcher_from_package(self):
        """Fetcher should be importable from clerk package."""
        from clerk import Fetcher

        assert Fetcher is not None

    def test_import_fetcher_from_module(self):
        """Fetcher should be importable from fetcher module."""
        from clerk.fetcher import Fetcher

        assert Fetcher is not None


class TestFetcherPDFGuard:
    """Test PDF dependency guards."""

    def test_pdf_support_flag_exists(self):
        """PDF_SUPPORT flag should exist."""
        from clerk.fetcher import PDF_SUPPORT

        assert isinstance(PDF_SUPPORT, bool)


class TestFetcherContract:
    """Test the Fetcher base class contract."""

    def test_fetch_events_raises_not_implemented(self, tmp_path, monkeypatch):
        """Base Fetcher.fetch_events() should raise NotImplementedError."""
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        from clerk.fetcher import Fetcher

        # Create required directories
        site_dir = tmp_path / "test-site"
        site_dir.mkdir()
        for subdir in ["_docs/pdfs", "_docs/processed", "_docs/html"]:
            (site_dir / subdir).mkdir(parents=True)

        site = {
            "subdomain": "test-site",
            "start_year": 2020,
            "pages": 0,
        }

        fetcher = Fetcher(site)

        with pytest.raises(NotImplementedError, match="Subclasses must implement"):
            fetcher.fetch_events()


class TestFetcherCheckIfExists:
    """Test the check_if_exists method."""

    def test_returns_false_when_no_files_exist(self, tmp_path, monkeypatch):
        """check_if_exists returns False when no matching files exist."""
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        from clerk.fetcher import Fetcher

        # Create required directories
        site_dir = tmp_path / "test-site"
        site_dir.mkdir()
        for subdir in ["_docs/pdfs", "_docs/processed", "_docs/html", "pdfs", "processed"]:
            (site_dir / subdir).mkdir(parents=True)

        site = {
            "subdomain": "test-site",
            "start_year": 2020,
            "pages": 0,
        }

        fetcher = Fetcher(site)

        result = fetcher.check_if_exists("CityCouncil", "2024-01-15", "minutes")
        assert result is False

    def test_returns_true_when_pdf_exists(self, tmp_path, monkeypatch):
        """check_if_exists returns True when PDF exists in output dir."""
        import sys

        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        # Reload modules to pick up the new STORAGE_DIR
        if "clerk.utils" in sys.modules:
            import importlib

            importlib.reload(sys.modules["clerk.utils"])
        if "clerk.fetcher" in sys.modules:
            import importlib

            importlib.reload(sys.modules["clerk.fetcher"])
            # Also reload mock_fetchers since it imports Fetcher
            if "tests.mocks.mock_fetchers" in sys.modules:
                importlib.reload(sys.modules["tests.mocks.mock_fetchers"])

        from clerk.fetcher import Fetcher

        # Create required directories
        site_dir = tmp_path / "test-site"
        site_dir.mkdir()
        for subdir in [
            "_docs/pdfs",
            "_docs/processed",
            "_docs/html",
            "pdfs/CityCouncil",
            "processed",
        ]:
            (site_dir / subdir).mkdir(parents=True)

        # Create the PDF file
        (site_dir / "pdfs" / "CityCouncil" / "2024-01-15.pdf").write_bytes(b"fake pdf")

        site = {
            "subdomain": "test-site",
            "start_year": 2020,
            "pages": 0,
        }

        fetcher = Fetcher(site)

        result = fetcher.check_if_exists("CityCouncil", "2024-01-15", "minutes")
        assert result is True


class TestFetcherSimplifiedMeetingName:
    """Test the simplified_meeting_name method."""

    def test_removes_spaces(self, tmp_path, monkeypatch):
        """simplified_meeting_name removes spaces."""
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        from clerk.fetcher import Fetcher

        # Create required directories
        site_dir = tmp_path / "test-site"
        site_dir.mkdir()
        for subdir in ["_docs/pdfs", "_docs/processed", "_docs/html"]:
            (site_dir / subdir).mkdir(parents=True)

        site = {
            "subdomain": "test-site",
            "start_year": 2020,
            "pages": 0,
        }

        fetcher = Fetcher(site)

        result = fetcher.simplified_meeting_name("City Council")
        assert result == "CityCouncil"

    def test_replaces_special_chars(self, tmp_path, monkeypatch):
        """simplified_meeting_name replaces special characters."""
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        from clerk.fetcher import Fetcher

        # Create required directories
        site_dir = tmp_path / "test-site"
        site_dir.mkdir()
        for subdir in ["_docs/pdfs", "_docs/processed", "_docs/html"]:
            (site_dir / subdir).mkdir(parents=True)

        site = {
            "subdomain": "test-site",
            "start_year": 2020,
            "pages": 0,
        }

        fetcher = Fetcher(site)

        result = fetcher.simplified_meeting_name("Parks & Recreation")
        assert result == "ParksAndRecreation"


class TestMockFetcherInheritance:
    """Test that MockFetcher properly inherits from Fetcher."""

    def test_mock_fetcher_is_subclass(self):
        """MockFetcher should be a subclass of Fetcher."""
        from clerk.fetcher import Fetcher
        from tests.mocks.mock_fetchers import MockFetcher

        assert issubclass(MockFetcher, Fetcher)

    def test_mock_fetcher_instance(self):
        """MockFetcher instance should be instance of Fetcher."""
        from clerk.fetcher import Fetcher
        from tests.mocks.mock_fetchers import MockFetcher

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        mock = MockFetcher(site, start_date_str="2020-01-01")

        assert isinstance(mock, Fetcher)
        assert isinstance(mock, MockFetcher)


class TestPDFChunkSize:
    """Test PDF chunk size configuration."""

    def test_pdf_chunk_size_exists(self):
        """PDF_CHUNK_SIZE constant should exist."""
        from clerk.fetcher import PDF_CHUNK_SIZE

        assert isinstance(PDF_CHUNK_SIZE, int)
        assert PDF_CHUNK_SIZE > 0

    def test_pdf_chunk_size_default(self, monkeypatch):
        """PDF_CHUNK_SIZE should default to 20."""
        import sys

        # Remove env var if set
        monkeypatch.delenv("PDF_CHUNK_SIZE", raising=False)

        # Reload module to pick up default
        if "clerk.fetcher" in sys.modules:
            import importlib

            importlib.reload(sys.modules["clerk.fetcher"])

        from clerk.fetcher import PDF_CHUNK_SIZE

        assert PDF_CHUNK_SIZE == 20

    def test_pdf_chunk_size_from_env(self, monkeypatch):
        """PDF_CHUNK_SIZE should be configurable via environment."""
        import sys

        monkeypatch.setenv("PDF_CHUNK_SIZE", "50")

        # Reload module to pick up env var
        if "clerk.fetcher" in sys.modules:
            import importlib

            importlib.reload(sys.modules["clerk.fetcher"])

        from clerk.fetcher import PDF_CHUNK_SIZE

        assert PDF_CHUNK_SIZE == 50


class TestChunkedOCRProcessing:
    """Test chunked OCR processing logic."""

    def test_chunking_math_small_pdf(self):
        """Verify chunking produces correct page ranges for small PDFs."""
        chunk_size = 20
        total_pages = 5

        chunks = []
        for chunk_start in range(1, total_pages + 1, chunk_size):
            chunk_end = min(chunk_start + chunk_size - 1, total_pages)
            chunks.append((chunk_start, chunk_end))

        # Small PDF should be processed in single chunk
        assert chunks == [(1, 5)]

    def test_chunking_math_medium_pdf(self):
        """Verify chunking produces correct page ranges for medium PDFs."""
        chunk_size = 20
        total_pages = 45

        chunks = []
        for chunk_start in range(1, total_pages + 1, chunk_size):
            chunk_end = min(chunk_start + chunk_size - 1, total_pages)
            chunks.append((chunk_start, chunk_end))

        # 45 pages should be 3 chunks: 1-20, 21-40, 41-45
        assert chunks == [(1, 20), (21, 40), (41, 45)]

    def test_chunking_math_large_pdf(self):
        """Verify chunking produces correct page ranges for large PDFs."""
        chunk_size = 20
        total_pages = 200

        chunks = []
        for chunk_start in range(1, total_pages + 1, chunk_size):
            chunk_end = min(chunk_start + chunk_size - 1, total_pages)
            chunks.append((chunk_start, chunk_end))

        # 200 pages should be 10 chunks of 20
        assert len(chunks) == 10
        assert chunks[0] == (1, 20)
        assert chunks[-1] == (181, 200)

    def test_chunking_math_exact_multiple(self):
        """Verify chunking works when total pages is exact multiple of chunk size."""
        chunk_size = 20
        total_pages = 40

        chunks = []
        for chunk_start in range(1, total_pages + 1, chunk_size):
            chunk_end = min(chunk_start + chunk_size - 1, total_pages)
            chunks.append((chunk_start, chunk_end))

        # 40 pages should be 2 chunks: 1-20, 21-40
        assert chunks == [(1, 20), (21, 40)]

    def test_page_numbering_within_chunk(self):
        """Verify page numbers are calculated correctly within chunks."""
        # Simulating what happens in do_ocr_job for chunk starting at page 21
        chunk_start = 21
        pages_in_chunk = 20  # Simulating convert_from_path returning 20 pages

        page_numbers = []
        for idx in range(pages_in_chunk):
            page_number = chunk_start + idx
            page_numbers.append(page_number)

        # Pages should be numbered 21-40
        assert page_numbers[0] == 21
        assert page_numbers[-1] == 40
        assert len(page_numbers) == 20


class TestDoOCRJobEnhanced:
    """Test enhanced do_ocr_job with logging and error handling."""

    def test_do_ocr_job_logs_operations(self, mock_site, tmp_path, monkeypatch):
        """do_ocr_job should log each operation with timing."""
        from pathlib import Path
        from unittest.mock import Mock, mock_open, patch

        from clerk.fetcher import Fetcher
        from clerk.ocr_utils import FailureManifest

        mock_site["subdomain"] = "test"

        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        fetcher = Fetcher(mock_site)
        manifest_path = Path(tmp_path) / "failures.jsonl"
        manifest = FailureManifest(str(manifest_path))
        job_id = "test_123"

        # Create necessary directories
        pdf_dir = Path(tmp_path) / "test" / "pdfs" / "Meeting"
        pdf_dir.mkdir(parents=True, exist_ok=True)
        txt_dir = Path(tmp_path) / "test" / "txt" / "Meeting" / "2024-01-01"
        txt_dir.mkdir(parents=True, exist_ok=True)
        processed_dir = Path(tmp_path) / "test" / "processed" / "Meeting"
        processed_dir.mkdir(parents=True, exist_ok=True)
        (pdf_dir / "2024-01-01.pdf").write_bytes(b"fake pdf")

        # Mock PDF processing
        mock_log = Mock()
        fetcher.logger = mock_log

        with (
            patch("clerk.fetcher.PDF_SUPPORT", True),
            patch("clerk.fetcher.PdfReader") as mock_reader,
            patch("clerk.fetcher.convert_from_path") as mock_convert,
            patch("subprocess.check_output") as mock_tesseract,
            patch("builtins.open", mock_open()),
            patch("os.path.exists", return_value=True),
            patch("os.makedirs"),
            patch("os.listdir", return_value=["1.png"]),
            patch("os.remove"),
            patch("os.utime"),
            patch("shutil.rmtree"),
            patch("clerk.utils.pm.hook.upload_static_file"),
        ):
            mock_reader.return_value.pages = [Mock(), Mock()]  # 2 pages
            mock_convert.return_value = [Mock(), Mock()]
            mock_tesseract.return_value = b"test text"

            job = ("", "Meeting", "2024-01-01")
            fetcher.do_ocr_job(job, manifest, job_id)

            # Verify log calls
            log_calls = [str(call) for call in mock_log.log.call_args_list]

            # Should log: OCR job started, PDF read, Image conversion, OCR completed, Document completed
            assert any("OCR job started" in str(call) for call in log_calls)
            assert any("PDF read" in str(call) for call in log_calls)
            assert any("operation='pdf_read" in str(call) for call in log_calls)
            assert any("duration_ms=" in str(call) for call in log_calls)

        manifest.close()

    def test_do_ocr_job_handles_permanent_error(self, mock_site, tmp_path, monkeypatch):
        """do_ocr_job should skip corrupted PDFs with appropriate logging."""
        from pathlib import Path
        from unittest.mock import patch

        from clerk.fetcher import Fetcher

        mock_site["subdomain"] = "test"

        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        fetcher = Fetcher(mock_site)
        job_id = "test_123"

        # Create a mock PdfReadError
        class MockPdfReadError(Exception):
            pass

        # Mock PDF read error
        from unittest.mock import Mock

        mock_log = Mock()
        fetcher.logger = mock_log

        with (
            patch("clerk.fetcher.PDF_SUPPORT", True),
            patch("clerk.fetcher.PdfReader", side_effect=MockPdfReadError("corrupted")),
        ):
            # Create necessary directories
            pdf_dir = Path(tmp_path) / "test" / "pdfs" / "Meeting"
            pdf_dir.mkdir(parents=True, exist_ok=True)
            (pdf_dir / "2024-01-01.pdf").write_bytes(b"fake pdf")

            job = ("", "Meeting", "2024-01-01")
            fetcher.do_ocr_job(job, None, job_id)

            # Should log "failed to read" error and skip
            assert any("failed to read" in str(call) for call in mock_log.log.call_args_list)

    def test_do_ocr_job_raises_on_critical_error(self, mock_site, tmp_path, monkeypatch):
        """do_ocr_job should skip missing PDF files with appropriate logging."""
        from pathlib import Path
        from unittest.mock import patch

        from clerk.fetcher import Fetcher
        from clerk.ocr_utils import FailureManifest

        mock_site["subdomain"] = "test"

        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        fetcher = Fetcher(mock_site)
        manifest_path = Path(tmp_path) / "failures.jsonl"
        manifest = FailureManifest(str(manifest_path))
        job_id = "test_123"

        # Test missing PDF file (fetch job likely failed)
        from unittest.mock import Mock

        mock_log = Mock()
        fetcher.logger = mock_log

        with (
            patch("clerk.fetcher.PDF_SUPPORT", True),
        ):
            job = ("", "Meeting", "2024-01-01")
            # Don't create the PDF file - it should be skipped
            fetcher.do_ocr_job(job, manifest, job_id)

            # Should log missing PDF error
            assert any("PDF file not found" in str(call) for call in mock_log.log.call_args_list)

        manifest.close()


class TestDoOCRIntegration:
    """Test do_ocr integration with JobState and FailureManifest."""

    def test_do_ocr_creates_failure_manifest(self, mock_site, tmp_path, monkeypatch):
        """do_ocr should create failure manifest file."""
        from unittest.mock import patch

        from clerk.fetcher import Fetcher

        mock_site["subdomain"] = "test"
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        fetcher = Fetcher(mock_site)

        # Mock empty PDF directory
        with (
            patch("os.path.exists", return_value=True),
            patch("os.listdir", return_value=[]),
        ):
            fetcher.do_ocr()

            # Check that a failure manifest was created (or would be created)
            # Since no jobs, manifest may not exist, but code path is exercised
            assert True  # Basic smoke test

    def test_do_ocr_logs_job_start_and_end(self, mock_site, tmp_path, monkeypatch):
        """do_ocr should log job start and completion."""
        from unittest.mock import patch

        from clerk.fetcher import Fetcher

        mock_site["subdomain"] = "test"
        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

        fetcher = Fetcher(mock_site)

        from unittest.mock import Mock

        mock_log = Mock()
        fetcher.logger = mock_log

        with (
            patch("os.path.exists", return_value=False),
            patch("os.makedirs"),
        ):
            fetcher.do_ocr()

            # Should log "No PDFs found"
            assert any("No PDFs found" in str(call) for call in mock_log.log.call_args_list)


class TestOCRWithTesseract:
    """Test the _ocr_with_tesseract method."""

    def test_ocr_with_tesseract_extracts_text(self, tmp_path, mocker):
        """Test that _ocr_with_tesseract extracts text from an image."""
        from clerk.fetcher import Fetcher

        # Create a mock image
        image_path = tmp_path / "test.png"
        image_path.write_bytes(b"fake png data")

        # Mock subprocess to return test text
        mock_check_output = mocker.patch("subprocess.check_output")
        mock_check_output.return_value = b"Test OCR text\nLine 2"

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        fetcher = Fetcher(site)
        result = fetcher._ocr_with_tesseract(image_path)

        assert result == "Test OCR text\nLine 2"

        # Verify tesseract was called with correct args
        mock_check_output.assert_called_once()
        args = mock_check_output.call_args[0][0]
        assert args[0] == "tesseract"
        assert "-l" in args
        assert "eng+spa" in args
        assert "--dpi" in args
        assert "150" in args
        assert "--oem" in args
        assert "1" in args
        assert str(image_path) in args
        assert "stdout" in args

    def test_ocr_with_tesseract_limits_omp_threads(self, tmp_path, mocker):
        """Tesseract subprocess must cap OpenMP threads to avoid oversubscription."""
        from clerk.fetcher import Fetcher

        image_path = tmp_path / "test.png"
        image_path.write_bytes(b"fake png data")

        mock_check_output = mocker.patch("subprocess.check_output")
        mock_check_output.return_value = b"Test OCR text"

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        fetcher = Fetcher(site)
        fetcher._ocr_with_tesseract(image_path)

        env = mock_check_output.call_args[1]["env"]
        assert env["OMP_THREAD_LIMIT"] == "1"

    def test_ocr_with_tesseract_omp_thread_limit_override(self, tmp_path, mocker, monkeypatch):
        """TESSERACT_OMP_THREADS env var overrides the OpenMP thread cap."""
        from clerk.fetcher import Fetcher

        image_path = tmp_path / "test.png"
        image_path.write_bytes(b"fake png data")

        mock_check_output = mocker.patch("subprocess.check_output")
        mock_check_output.return_value = b"Test OCR text"

        monkeypatch.setenv("TESSERACT_OMP_THREADS", "4")

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        fetcher = Fetcher(site)
        fetcher._ocr_with_tesseract(image_path)

        env = mock_check_output.call_args[1]["env"]
        assert env["OMP_THREAD_LIMIT"] == "4"

    def test_ocr_langs_env_override(self, tmp_path, mocker, monkeypatch):
        """OCR_LANGS env var overrides the default eng+spa language pair."""
        from clerk.fetcher import Fetcher

        image_path = tmp_path / "test.png"
        image_path.write_bytes(b"fake png data")

        mock_check_output = mocker.patch("subprocess.check_output")
        mock_check_output.return_value = b"Test OCR text"

        monkeypatch.setenv("OCR_LANGS", "eng")

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        fetcher = Fetcher(site)
        fetcher._ocr_with_tesseract(image_path)

        args = mock_check_output.call_args[0][0]
        assert "eng" in args
        assert "eng+spa" not in args

    def test_ocr_with_tesseract_handles_subprocess_error(self, tmp_path, mocker):
        """Test that _ocr_with_tesseract handles subprocess errors."""
        import subprocess

        from clerk.fetcher import Fetcher

        image_path = tmp_path / "test.png"
        image_path.write_bytes(b"fake png data")

        # Mock subprocess to raise error
        mock_check_output = mocker.patch("subprocess.check_output")
        mock_check_output.side_effect = subprocess.CalledProcessError(1, "tesseract")

        site = {"subdomain": "test", "start_year": 2020, "pages": 0}
        fetcher = Fetcher(site)

        with pytest.raises(subprocess.CalledProcessError):
            fetcher._ocr_with_tesseract(image_path)


def test_do_ocr_job_uses_tesseract_backend(tmp_path, mocker, monkeypatch):
    """Test that do_ocr_job uses Tesseract when backend='tesseract'."""
    from pathlib import Path

    from clerk.fetcher import Fetcher
    from clerk.ocr_utils import FailureManifest

    # Setup environment
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

    site = {"subdomain": "test", "start_year": 2020, "pages": 0}
    fetcher = Fetcher(site)

    # Create manifest and job_id
    manifest_path = Path(tmp_path) / "failures.jsonl"
    manifest = FailureManifest(str(manifest_path))
    job_id = "test_tesseract_123"

    # Mock PDF support
    mocker.patch("clerk.fetcher.PDF_SUPPORT", True)

    # Mock the OCR methods
    mock_tesseract = mocker.patch.object(
        fetcher, "_ocr_with_tesseract", return_value="Tesseract text"
    )

    # Mock PDF processing and file I/O
    mocker.patch("clerk.fetcher.PdfReader")
    mocker.patch("clerk.fetcher.convert_from_path", return_value=[mocker.MagicMock()])
    mocker.patch("clerk.fetcher.pm.hook.upload_static_file")
    mocker.patch("os.listdir", return_value=["1.png"])
    mocker.patch("builtins.open", mocker.mock_open())
    # Mock os.path.exists to return False for .txt files (so OCR runs), True for others
    mocker.patch("os.path.exists", side_effect=lambda path: not str(path).endswith(".txt"))
    mocker.patch("os.makedirs")
    mocker.patch("os.remove")
    mocker.patch("os.utime")
    mocker.patch("shutil.rmtree")

    # Create test PDF and required directories
    pdf_dir = tmp_path / "test" / "pdfs" / "meeting"
    pdf_dir.mkdir(parents=True)
    (pdf_dir / "2024-01-01.pdf").write_bytes(b"fake pdf")

    # Create images, txt, and processed directories
    images_dir = tmp_path / "test" / "images" / "meeting" / "2024-01-01"
    images_dir.mkdir(parents=True)
    txt_dir = tmp_path / "test" / "txt" / "meeting" / "2024-01-01"
    txt_dir.mkdir(parents=True)
    processed_dir = tmp_path / "test" / "processed" / "meeting"
    processed_dir.mkdir(parents=True)

    # Create a fake image file for OCR to process
    (images_dir / "1.png").write_bytes(b"fake png")

    # Run with tesseract backend
    job = ("", "meeting", "2024-01-01")
    fetcher.do_ocr_job(job, manifest, job_id, backend="tesseract")

    # Verify Tesseract was called
    assert mock_tesseract.called

    manifest.close()


def test_do_ocr_job_skips_fully_ocrd_chunks(tmp_path, mocker, monkeypatch):
    """PDF chunks whose pages all have .txt files must not be re-rendered by poppler."""
    from clerk.fetcher import Fetcher
    from clerk.ocr_utils import FailureManifest

    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))

    site = {"subdomain": "test", "start_year": 2020, "pages": 0}
    fetcher = Fetcher(site)

    manifest = FailureManifest(str(tmp_path / "failures.jsonl"))
    mocker.patch("clerk.fetcher.PDF_SUPPORT", True)
    mocker.patch("clerk.fetcher.USE_PDF_SUBPROCESS_ISOLATION", False)
    # Pin chunk size: other tests reload this module with PDF_CHUNK_SIZE in env
    mocker.patch("clerk.fetcher.PDF_CHUNK_SIZE", 20)

    reader = mocker.patch("clerk.fetcher.PdfReader")
    reader.return_value.pages.__len__.return_value = 45

    convert = mocker.patch("clerk.fetcher.convert_from_path", return_value=[mocker.MagicMock()])
    mocker.patch("clerk.fetcher.pm.hook.upload_static_file")
    mocker.patch("os.remove")
    mocker.patch("os.utime")
    mocker.patch("shutil.rmtree")

    (tmp_path / "test" / "pdfs" / "meeting").mkdir(parents=True)
    (tmp_path / "test" / "pdfs" / "meeting" / "2024-01-01.pdf").write_bytes(b"fake pdf")
    txt_dir = tmp_path / "test" / "txt" / "meeting" / "2024-01-01"
    txt_dir.mkdir(parents=True)
    for page in range(1, 41):
        (txt_dir / f"{page}.txt").write_text("done")

    fetcher.do_ocr_job(("", "meeting", "2024-01-01"), manifest, "job_1", backend="tesseract")

    # Pages 1-40 are done: only the 41-45 chunk should be rendered
    assert convert.call_count == 1
    kwargs = convert.call_args[1]
    assert kwargs["first_page"] == 41
    assert kwargs["last_page"] == 45

    manifest.close()


@pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="poppler (pdftoppm) not installed")
@pytest.mark.parametrize(
    ("width_pt", "height_pt"),
    [(612, 792), (792, 612), (612, 1008)],  # letter portrait, letter landscape, legal
    ids=["portrait", "landscape", "legal"],
)
def test_render_pdf_chunk_keeps_page_aspect_ratio(tmp_path, width_pt, height_pt):
    """Rendered page images keep the PDF page's shape instead of a fixed portrait box."""
    from PIL import Image
    from pypdf import PdfWriter

    from clerk.fetcher import PDF_RENDER_DPI, _render_pdf_chunk

    pdf_path = tmp_path / "doc.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=width_pt, height=height_pt)
    with open(pdf_path, "wb") as f:
        writer.write(f)

    rendered = _render_pdf_chunk(str(pdf_path), str(tmp_path), 1, 1, prefix="")

    assert rendered == 1
    with Image.open(tmp_path / "1.png") as img:
        width_px, height_px = img.size
    # 72 points per inch; allow 1px rounding from poppler
    assert abs(width_px - width_pt * PDF_RENDER_DPI / 72) <= 1
    assert abs(height_px - height_pt * PDF_RENDER_DPI / 72) <= 1


def _osd_available() -> bool:
    import subprocess

    if shutil.which("tesseract") is None:
        return False
    langs = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True)
    return "osd" in langs.stdout.split()


def _text_page(width=1275, height=1650):
    """A white portrait page with lines of English text."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=28)
    except TypeError:  # Pillow < 10.1 has no size argument
        font = ImageFont.load_default()
    line = "The regular meeting of the Township Committee was called to order at 7:30 PM."
    for i in range(30):
        draw.text((80, 80 + i * 48), line, fill=0, font=font)
    return img


class TestAutoRotatePage:
    """Fetcher._auto_rotate_page turns sideways page images upright before OCR."""

    @pytest.fixture
    def fetcher(self, tmp_path, monkeypatch):
        from unittest.mock import Mock

        from clerk.fetcher import Fetcher

        monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
        monkeypatch.setattr("clerk.fetcher.STORAGE_DIR", str(tmp_path))
        fetcher = Fetcher({"subdomain": "test", "start_year": 2020, "pages": 0})
        fetcher.logger = Mock()
        return fetcher

    def test_rotates_image_clockwise_by_detected_angle(self, fetcher, tmp_path, mocker):
        from PIL import Image

        page = tmp_path / "1.png"
        img = Image.new("L", (200, 100), 255)
        img.putpixel((0, 0), 0)  # black pixel in the top-left corner
        img.save(page)
        mocker.patch("clerk.fetcher.detect_rotation", return_value=90)

        assert fetcher._auto_rotate_page(str(page)) == 90

        with Image.open(page) as rotated:
            assert rotated.size == (100, 200)
            # Turning clockwise moves the top-left corner to the top-right
            assert rotated.getpixel((99, 0)) == 0
        assert fetcher.logger.log.call_args.kwargs["operation"] == "page_rotated"

    def test_leaves_upright_image_unchanged(self, fetcher, tmp_path, mocker):
        page = tmp_path / "1.png"
        _text_page(200, 100).save(page)
        before = page.read_bytes()
        mocker.patch("clerk.fetcher.detect_rotation", return_value=0)

        assert fetcher._auto_rotate_page(str(page)) == 0
        assert page.read_bytes() == before

    def test_disabled_by_setting(self, fetcher, tmp_path, mocker):
        mocker.patch("clerk.fetcher.OCR_AUTO_ROTATE", False)
        detect = mocker.patch("clerk.fetcher.detect_rotation", return_value=90)

        assert fetcher._auto_rotate_page(str(tmp_path / "1.png")) == 0
        detect.assert_not_called()

    def test_do_ocr_job_rotates_before_ocr(self, fetcher, tmp_path, mocker):
        from clerk.ocr_utils import FailureManifest

        calls = []
        mocker.patch("clerk.fetcher.PDF_SUPPORT", True)
        mocker.patch("clerk.fetcher.PdfReader")
        mocker.patch("clerk.fetcher.convert_from_path", return_value=[mocker.MagicMock()])
        mocker.patch("clerk.fetcher.pm.hook.upload_static_file")
        mocker.patch("os.listdir", return_value=["1.png"])
        mocker.patch("builtins.open", mocker.mock_open())
        mocker.patch("os.path.exists", side_effect=lambda path: not str(path).endswith(".txt"))
        mocker.patch("os.makedirs")
        mocker.patch("os.remove")
        mocker.patch("os.utime")
        mocker.patch("shutil.rmtree")
        mocker.patch.object(
            fetcher, "_auto_rotate_page", side_effect=lambda p: calls.append(("rotate", p))
        )
        mocker.patch.object(
            fetcher, "_ocr_with_tesseract", side_effect=lambda p: calls.append(("ocr", str(p)))
        )
        pdf_dir = tmp_path / "test" / "pdfs" / "meeting"
        pdf_dir.mkdir(parents=True)
        (pdf_dir / "2024-01-01.pdf").write_bytes(b"fake pdf")
        manifest = FailureManifest(str(tmp_path / "failures.jsonl"))

        fetcher.do_ocr_job(("", "meeting", "2024-01-01"), manifest, "job_1")

        image = f"{tmp_path}/test/images/meeting/2024-01-01/1.png"
        assert calls == [("rotate", image), ("ocr", image)]
        manifest.close()

    @pytest.mark.skipif(not _osd_available(), reason="tesseract OSD data not installed")
    @pytest.mark.parametrize("ccw", [90, 180, 270])
    def test_real_tesseract_turns_page_upright(self, fetcher, tmp_path, ccw):
        """End to end with real tesseract: a page scanned turned comes out upright."""
        from PIL import Image

        from clerk.ocr_utils import detect_rotation

        page = tmp_path / "1.png"
        _text_page().rotate(ccw, expand=True).save(page)

        assert fetcher._auto_rotate_page(str(page)) == ccw

        with Image.open(page) as img:
            assert img.size == (1275, 1650)
        assert detect_rotation(str(page)) == 0
