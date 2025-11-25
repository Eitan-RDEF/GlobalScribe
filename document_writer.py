import io
from typing import List, Tuple, Optional
from docx import Document
from config import CHUNK_OVERLAP_SEC

# --------------------------------------------------
# Helper: Calculate unique time ranges accounting for overlap
# --------------------------------------------------
def calculate_unique_time_ranges(
    time_ranges: List[Tuple[float, float]]
) -> List[Tuple[float, float, Optional[float]]]:
    """
    Calculate unique time ranges from overlapping chunks.
    Returns list of (start, end, overlap_end) tuples where overlap_end
    indicates where overlap with previous chunk ends (None if no overlap).
    This is the end time of the previous chunk when there's overlap.
    """
    if not time_ranges:
        return []
    
    unique_ranges = []
    for i, (start_sec, end_sec) in enumerate(time_ranges):
        if i == 0:
            # First chunk: no overlap
            unique_ranges.append((start_sec, end_sec, None))
        else:
            # Check for overlap with previous chunk
            prev_start, prev_end, _ = unique_ranges[-1]
            if start_sec < prev_end:
                # There's overlap - overlap_end is where the previous chunk ended
                overlap_end = prev_end
                unique_ranges.append((start_sec, end_sec, overlap_end))
            else:
                # No overlap
                unique_ranges.append((start_sec, end_sec, None))
    
    return unique_ranges


# --------------------------------------------------
# Helper: build combined DOCX for full transcript
# --------------------------------------------------
def build_combined_doc(
    transcripts: List[str],
    time_ranges: List[Tuple[float, float]],
    original_name: str,
    handle_overlap: bool = True,
    overlap_sec: int = CHUNK_OVERLAP_SEC,
) -> bytes:
    """
    Create a single combined .docx file with all transcripts appended.
    Each chunk is separated by a heading and a page break (except after last).
    
    :param handle_overlap: If True, marks overlap regions and shows accurate time ranges.
                          If False, shows full chunk ranges (legacy behavior).
    :param overlap_sec: The overlap duration in seconds used for this transcription.
    """
    doc = Document()

    doc.add_heading("Audio Transcript", level=1)
    doc.add_paragraph(f"Original file: {original_name}")
    doc.add_paragraph(f"Number of chunks: {len(transcripts)}")
    if handle_overlap:
        doc.add_paragraph(
            f"Note: Chunks overlap by {overlap_sec} seconds to ensure continuity. "
            "Overlap regions are marked in the transcript."
        )
    doc.add_paragraph("")

    if handle_overlap:
        # Calculate unique time ranges
        unique_ranges = calculate_unique_time_ranges(time_ranges)
        
        for i, (text, (start_sec, end_sec, overlap_end)) in enumerate(
            zip(transcripts, unique_ranges),
            start=1,
        ):
            # Format time range display
            if overlap_end is not None:
                # Show both the full range and where overlap ends
                overlap_start = start_sec
                time_label = (
                    f"{start_sec:.1f}–{end_sec:.1f} seconds "
                    f"(overlaps with previous chunk: {overlap_start:.1f}–{overlap_end:.1f}s)"
                )
            else:
                time_label = f"{start_sec:.1f}–{end_sec:.1f} seconds"
            
            doc.add_heading(
                f"Chunk {i} ({time_label})",
                level=2,
            )
            
            if overlap_end is not None:
                # Add a note about the overlap
                overlap_start = start_sec
                doc.add_paragraph(
                    f"⚠️ This chunk overlaps with the previous chunk from "
                    f"{overlap_start:.1f} to {overlap_end:.1f} seconds. "
                    f"The overlap region may appear in both chunks.",
                    style="Intense Quote"
                )
            
            doc.add_paragraph(text if text else "[Empty transcript for this chunk]")

            if i < len(transcripts):
                # Add a page break after every chunk except the last
                doc.add_page_break()
    else:
        # Legacy behavior: show full ranges without overlap handling
        for i, (text, (start_sec, end_sec)) in enumerate(
            zip(transcripts, time_ranges),
            start=1,
        ):
            doc.add_heading(
                f"Chunk {i} ({start_sec:.1f}–{end_sec:.1f} seconds)",
                level=2,
            )
            doc.add_paragraph(text if text else "[Empty transcript for this chunk]")

            if i < len(transcripts):
                # Add a page break after every chunk except the last
                doc.add_page_break()

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def save_stitched_doc(text: str, original_name: str) -> bytes:
    """
    Save the stitched, seamless transcript to a DOCX file.
    """
    doc = Document()
    doc.add_heading("Audio Transcript (Seamless)", level=1)
    doc.add_paragraph(f"Original file: {original_name}")
    doc.add_paragraph("Note: This transcript has been automatically stitched to remove overlaps.")
    doc.add_paragraph("")
    
    doc.add_paragraph(text)
    
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
