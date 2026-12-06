import json
import subprocess
import tempfile
import time
from pathlib import Path
from unittest.mock import Mock, patch
from xml.etree.ElementTree import ParseError

import httpx
import pytest

from clerk.ocr_utils import (
    CRITICAL_ERRORS,
    PERMANENT_ERRORS,
    TRANSIENT_ERRORS,
    FailureManifest,
    JobState,
    print_progress,
    retry_on_transient,
)

# Import PdfReadError from the module we're testing to ensure we test the same class
try:
    from pypdf.errors import PdfReadError
except ImportError:
    from clerk.ocr_utils import PdfReadError


def test_transient_errors_tuple():
    """Transient errors should include network and temporary file issues."""
    assert httpx.ConnectTimeout in TRANSIENT_ERRORS
    assert httpx.ReadTimeout in TRANSIENT_ERRORS
    assert httpx.RemoteProtocolError in TRANSIENT_ERRORS
    assert BlockingIOError in TRANSIENT_ERRORS
    assert ChildProcessError in TRANSIENT_ERRORS
    assert InterruptedError in TRANSIENT_ERRORS


def test_permanent_errors_tuple():
    """Permanent errors should include corrupted files and process failures."""
    assert PdfReadError in PERMANENT_ERRORS
    assert subprocess.CalledProcessError in PERMANENT_ERRORS
    assert ParseError in PERMANENT_ERRORS


def test_critical_errors_tuple():
    """Critical errors should include missing resources and permissions."""
    assert FileNotFoundError in CRITICAL_ERRORS
    assert PermissionError in CRITICAL_ERRORS
    assert ImportError in CRITICAL_ERRORS


def test_job_state_initialization():
    """JobState should initialize with job_id and total_documents."""
    state = JobState(job_id="test_123", total_documents=100)

    assert state.job_id == "test_123"
    assert state.total_documents == 100
    assert state.completed == 0
    assert state.failed == 0
    assert state.skipped == 0
    assert state.current_document is None
    assert isinstance(state.start_time, float)


def test_progress_pct_zero_completed():
    """Progress should be 0% when no documents processed."""
    state = JobState(job_id="test", total_documents=100)
    assert state.progress_pct() == 0.0


def test_progress_pct_partial():
    """Progress should calculate correctly with mixed results."""
    state = JobState(job_id="test", total_documents=100)
    state.completed = 40
    state.failed = 5
    state.skipped = 5

    assert state.progress_pct() == 50.0  # 50/100


def test_progress_pct_complete():
    """Progress should be 100% when all documents processed."""
    state = JobState(job_id="test", total_documents=100)
    state.completed = 90
    state.failed = 10

    assert state.progress_pct() == 100.0


def test_eta_seconds_no_progress():
    """ETA should be None when no documents processed."""
    state = JobState(job_id="test", total_documents=100)
    assert state.eta_seconds() is None


def test_eta_seconds_with_progress():
    """ETA should estimate time remaining based on current rate."""
    state = JobState(job_id="test", total_documents=100)
    state.start_time = time.time() - 10  # Started 10 seconds ago
    state.completed = 10  # Completed 10 documents

    eta = state.eta_seconds()

    # Should take ~90 seconds more (10 docs in 10s = 1 doc/s, 90 remaining)
    assert eta is not None
    assert 85 < eta < 95  # Allow some tolerance


def test_job_state_zero_total_documents():
    """JobState should handle zero total documents gracefully."""
    state = JobState(job_id="test", total_documents=0)
    assert state.progress_pct() == 0.0
    assert state.eta_seconds() is None


def test_failure_manifest_creates_file():
    """FailureManifest should create file in append mode."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_path = Path(tmpdir) / "failures.jsonl"
        with FailureManifest(str(manifest_path)):
            pass

        assert manifest_path.exists()


def test_failure_manifest_record_failure():
    """FailureManifest should write JSONL entries."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_path = Path(tmpdir) / "failures.jsonl"
        with FailureManifest(str(manifest_path)) as manifest:
            manifest.record_failure(
                job_id="test_123",
                document_path="pdfs/Meeting/2024-01-01.pdf",
                meeting="Meeting",
                date="2024-01-01",
                error_type="permanent",
                error_class="PdfReadError",
                error_message="Corrupted PDF",
                retry_count=3,
            )

        # Read and verify
        with open(manifest_path) as f:
            line = f.readline()
            entry = json.loads(line)

        assert entry["job_id"] == "test_123"
        assert entry["document_path"] == "pdfs/Meeting/2024-01-01.pdf"
        assert entry["meeting"] == "Meeting"
        assert entry["date"] == "2024-01-01"
        assert entry["error_type"] == "permanent"
        assert entry["error_class"] == "PdfReadError"
        assert entry["error_message"] == "Corrupted PDF"
        assert entry["retry_count"] == 3
        assert "failed_at" in entry


def test_failure_manifest_multiple_entries():
    """FailureManifest should write multiple JSONL entries."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_path = Path(tmpdir) / "failures.jsonl"
        with FailureManifest(str(manifest_path)) as manifest:
            manifest.record_failure(
                job_id="test",
                document_path="doc1.pdf",
                meeting="M1",
                date="2024-01-01",
                error_type="permanent",
                error_class="Error1",
                error_message="Error 1",
                retry_count=0,
            )
            manifest.record_failure(
                job_id="test",
                document_path="doc2.pdf",
                meeting="M2",
                date="2024-01-02",
                error_type="transient",
                error_class="Error2",
                error_message="Error 2",
                retry_count=3,
            )

        # Read and verify
        with open(manifest_path) as f:
            lines = f.readlines()

        assert len(lines) == 2
        entry1 = json.loads(lines[0])
        entry2 = json.loads(lines[1])
        assert entry1["document_path"] == "doc1.pdf"
        assert entry2["document_path"] == "doc2.pdf"


def test_failure_manifest_append_mode():
    """FailureManifest should append to existing file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_path = Path(tmpdir) / "failures.jsonl"

        # First manifest writes one entry
        with FailureManifest(str(manifest_path)) as manifest1:
            manifest1.record_failure(
                job_id="test",
                document_path="doc1.pdf",
                meeting="M",
                date="2024-01-01",
                error_type="permanent",
                error_class="E",
                error_message="E",
                retry_count=0,
            )

        # Second manifest appends another entry
        with FailureManifest(str(manifest_path)) as manifest2:
            manifest2.record_failure(
                job_id="test",
                document_path="doc2.pdf",
                meeting="M",
                date="2024-01-02",
                error_type="permanent",
                error_class="E",
                error_message="E",
                retry_count=0,
            )

        # Verify both entries exist
        with open(manifest_path) as f:
            lines = f.readlines()
        assert len(lines) == 2


def test_retry_on_transient_success_first_attempt():
    """Decorator should return immediately on success."""
    mock_func = Mock(return_value="success")
    decorated = retry_on_transient(max_attempts=3, delay_seconds=0.1)(mock_func)

    result = decorated()

    assert result == "success"
    assert mock_func.call_count == 1


def test_retry_on_transient_retries_transient_error():
    """Decorator should retry transient errors."""
    mock_func = Mock(
        side_effect=[httpx.ConnectTimeout("timeout"), httpx.ConnectTimeout("timeout"), "success"]
    )
    decorated = retry_on_transient(max_attempts=3, delay_seconds=0.1)(mock_func)

    with patch("time.sleep"):  # Don't actually sleep in tests
        result = decorated()

    assert result == "success"
    assert mock_func.call_count == 3


def test_retry_on_transient_exhausts_retries():
    """Decorator should raise after max_attempts."""
    mock_func = Mock(side_effect=httpx.ConnectTimeout("timeout"))
    decorated = retry_on_transient(max_attempts=3, delay_seconds=0.1)(mock_func)

    with patch("time.sleep"):
        try:
            decorated()
            raise AssertionError("Should have raised")
        except httpx.ConnectTimeout:
            pass

    assert mock_func.call_count == 3


def test_retry_on_transient_fails_fast_on_critical():
    """Decorator should not retry critical errors."""
    mock_func = Mock(side_effect=FileNotFoundError("missing"))
    decorated = retry_on_transient(max_attempts=3, delay_seconds=0.1)(mock_func)

    try:
        decorated()
        raise AssertionError("Should have raised")
    except FileNotFoundError:
        pass

    assert mock_func.call_count == 1  # No retries


def test_retry_on_transient_passes_through_permanent():
    """Decorator should not retry permanent errors (not in TRANSIENT or CRITICAL)."""
    # Use PdfReadError from ocr_utils (works even if pypdf is not installed)
    mock_func = Mock(side_effect=PdfReadError("corrupted"))
    decorated = retry_on_transient(max_attempts=3, delay_seconds=0.1)(mock_func)

    try:
        decorated()
        raise AssertionError("Should have raised")
    except PdfReadError:
        pass

    # Permanent errors pass through (not caught by decorator)
    assert mock_func.call_count == 1


def test_print_progress_with_no_eta():
    """print_progress should show 'calculating...' when no progress yet."""
    state = JobState(job_id="test", total_documents=100)

    with patch("clerk.ocr_utils.logger") as mock_logger:
        print_progress(state, subdomain="test.civic.band")

    # Verify log was called with correct message
    mock_logger.log.assert_called_once()
    call_args = mock_logger.log.call_args
    message = call_args[0][0]

    assert "OCR Progress:" in message
    assert "[0/100]" in message
    assert "0.0% complete" in message
    assert "0 failed" in message
    assert "calculating..." in message


def test_print_progress_with_progress():
    """print_progress should show percentage and ETA."""
    state = JobState(job_id="test", total_documents=100)
    state.start_time = time.time() - 10  # Started 10 seconds ago
    state.completed = 50

    with patch("clerk.ocr_utils.logger") as mock_logger:
        print_progress(state, subdomain="test.civic.band")

    # Verify log was called with correct message
    mock_logger.log.assert_called_once()
    call_args = mock_logger.log.call_args
    message = call_args[0][0]

    assert "OCR Progress:" in message
    assert "[50/100]" in message
    assert "50.0% complete" in message
    assert "0 failed" in message
    assert "ETA:" in message
    assert "s" in message  # Should show seconds


def test_print_progress_with_failures():
    """print_progress should show failed count."""
    state = JobState(job_id="test", total_documents=100)
    state.start_time = time.time() - 10
    state.completed = 40
    state.failed = 10

    with patch("clerk.ocr_utils.logger") as mock_logger:
        print_progress(state, subdomain="test.civic.band")

    # Verify log was called with correct message
    mock_logger.log.assert_called_once()
    call_args = mock_logger.log.call_args
    message = call_args[0][0]

    assert "[50/100]" in message
    assert "50.0% complete" in message
    assert "10 failed" in message


OSD_SAMPLE = """Page number: 0
Orientation in degrees: 270
Rotate: {rotate}
Orientation confidence: {confidence}
Script: Latin
Script confidence: 2.33
"""


@pytest.mark.parametrize("rotate", [90, 180, 270])
def test_parse_osd_rotation_returns_rotate_value(rotate):
    from clerk.ocr_utils import parse_osd_rotation

    output = OSD_SAMPLE.format(rotate=rotate, confidence="12.5")
    assert parse_osd_rotation(output, min_confidence=2.0) == rotate


def test_parse_osd_rotation_upright_page():
    from clerk.ocr_utils import parse_osd_rotation

    assert parse_osd_rotation(OSD_SAMPLE.format(rotate=0, confidence="20"), 2.0) == 0


def test_parse_osd_rotation_low_confidence_is_ignored():
    from clerk.ocr_utils import parse_osd_rotation

    assert parse_osd_rotation(OSD_SAMPLE.format(rotate=90, confidence="1.1"), 2.0) == 0


@pytest.mark.parametrize("output", ["", "garbage", "Rotate: abc\nOrientation confidence: 9"])
def test_parse_osd_rotation_unreadable_output(output):
    from clerk.ocr_utils import parse_osd_rotation

    assert parse_osd_rotation(output, 2.0) == 0


def test_detect_rotation_parses_tesseract_output(mocker):
    from clerk.ocr_utils import detect_rotation

    run = mocker.patch(
        "clerk.ocr_utils.subprocess.run",
        return_value=subprocess.CompletedProcess(
            args=[], returncode=0, stdout=OSD_SAMPLE.format(rotate=90, confidence="8"), stderr=""
        ),
    )

    assert detect_rotation("page.png", min_confidence=2.0) == 90
    cmd = run.call_args[0][0]
    assert cmd[:3] == ["tesseract", "page.png", "stdout"]
    assert "--psm" in cmd and cmd[cmd.index("--psm") + 1] == "0"


def test_detect_rotation_returns_zero_when_tesseract_fails(mocker):
    """Blank pages make tesseract OSD exit non-zero ("Too few characters")."""
    from clerk.ocr_utils import detect_rotation

    mocker.patch(
        "clerk.ocr_utils.subprocess.run",
        return_value=subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="Too few characters. Skipping this page"
        ),
    )

    assert detect_rotation("page.png") == 0


def test_detect_rotation_warns_once_when_osd_missing(mocker):
    import clerk.ocr_utils as ocr_utils

    mocker.patch.object(ocr_utils, "_osd_missing_warned", False)
    log = mocker.patch.object(ocr_utils.logger, "log")
    mocker.patch(
        "clerk.ocr_utils.subprocess.run",
        return_value=subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="Failed loading language 'osd'"
        ),
    )

    assert ocr_utils.detect_rotation("a.png") == 0
    assert ocr_utils.detect_rotation("b.png") == 0
    assert log.call_count == 1
    assert log.call_args.kwargs["operation"] == "osd_unavailable"


@pytest.mark.parametrize(
    "error", [FileNotFoundError("tesseract"), subprocess.TimeoutExpired("tesseract", 60)]
)
def test_detect_rotation_returns_zero_when_tesseract_cannot_run(mocker, error):
    from clerk.ocr_utils import detect_rotation

    mocker.patch("clerk.ocr_utils.subprocess.run", side_effect=error)

    assert detect_rotation("page.png") == 0
