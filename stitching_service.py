import streamlit as st
from typing import List, Tuple
from openai import OpenAI
from config import STITCHING_MODEL, STITCHING_CONTEXT_TOKENS

def stitch_transcripts(client: OpenAI, transcripts: List[str]) -> Tuple[str, bool]:
    """
    Stitch multiple transcript chunks into a single seamless text using an LLM.
    
    Returns:
        Tuple of (stitched_text, all_overlaps_found)
        - stitched_text: The merged transcript
        - all_overlaps_found: True if all overlaps were successfully detected and merged
    
    Logic:
    - If 1 chunk, return as is.
    - Iterate pairwise.
    - Identify boundary zone (end of A, start of B).
    - Ask LLM to merge them.
    - Reconstruct full text.
    """
    if not transcripts:
        return "", True
    if len(transcripts) == 1:
        return transcripts[0], True

    stitched_text = transcripts[0]
    overlap_detection_failures = 0

    # Progress bar for stitching
    progress_bar = st.progress(0.0)
    status_text = st.empty()

    total_pairs = len(transcripts) - 1

    for i in range(total_pairs):
        status_text.text(f"Stitching chunk {i+1} and {i+2}...")
        
        chunk_a = stitched_text
        chunk_b = transcripts[i+1]
        
        # We only need the end of A and start of B to find the overlap
        # Taking last ~1000 chars of A and first ~1000 chars of B
        # This should cover the 30-60s overlap easily
        context_window = 1000
        
        end_a = chunk_a[-context_window:] if len(chunk_a) > context_window else chunk_a
        start_b = chunk_b[:context_window] if len(chunk_b) > context_window else chunk_b
        
        prompt = (
            "The following are two consecutive chunks of a transcript that overlap. "
            "Your task is to merge them into a single seamless text by finding the overlapping region "
            "and removing the redundancy. Return ONLY the merged text for this boundary region. "
            "Do not add any introductory text or explanations.\n\n"
            f"--- END OF CHUNK 1 ---\n{end_a}\n\n"
            f"--- START OF CHUNK 2 ---\n{start_b}\n\n"
            "--- MERGED BOUNDARY ---\n"
        )

        try:
            response = client.chat.completions.create(
                model=STITCHING_MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that merges overlapping text seamlessly."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,
            )
            merged_boundary = response.choices[0].message.content.strip()
            
            # Check if overlap was detected by comparing lengths
            # If merged text is significantly shorter than sum of parts, overlap was found
            original_length = len(end_a) + len(start_b)
            merged_length = len(merged_boundary)
            
            # If merged text is less than 90% of original, we found overlap
            # Otherwise, the LLM likely just concatenated them
            if merged_length >= original_length * 0.9:
                overlap_detection_failures += 1
            
            # Reconstruct:
            prefix = chunk_a[:-len(end_a)] if len(chunk_a) > context_window else ""
            suffix = chunk_b[len(start_b):] if len(chunk_b) > context_window else ""
            
            stitched_text = prefix + merged_boundary + suffix
            
        except Exception as e:
            st.warning(f"Failed to stitch chunk {i+1} and {i+2}: {e}. Appending with separator.")
            stitched_text = stitched_text + "\n\n[STITCHING FAILED - POSSIBLE GAP/OVERLAP]\n\n" + chunk_b
            overlap_detection_failures += 1

        progress_bar.progress((i + 1) / total_pairs)

    status_text.empty()
    progress_bar.empty()
    
    all_overlaps_found = (overlap_detection_failures == 0)
    return stitched_text, all_overlaps_found
